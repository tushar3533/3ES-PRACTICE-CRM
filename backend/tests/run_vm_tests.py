import importlib
import os
import sqlite3
import sys
import types
import unittest
from datetime import date, datetime


def install_sqlite_sqlalchemy_shim():
    sa = types.ModuleType("sqlalchemy")
    sa_orm = types.ModuleType("sqlalchemy.orm")

    class _Type:
        def __init__(self, *args, **kwargs):
            pass

    class IntegerType(_Type): pass
    class FloatType(_Type): pass
    class BooleanType(_Type): pass
    class StringType(_Type): pass
    class TextType(_Type): pass
    class DateType(_Type): pass
    class DateTimeType(_Type): pass

    class Expr:
        def __init__(self, sql, params=()):
            self.sql = sql
            self.params = params

        def __and__(self, other):
            return Expr(f"({self.sql}) AND ({other.sql})", self.params + other.params)

        def __or__(self, other):
            return Expr(f"({self.sql}) OR ({other.sql})", self.params + other.params)

    class FieldRef:
        def __init__(self, model, name):
            self.model = model
            self.name = name

        def _val(self, v):
            if isinstance(v, (date, datetime)):
                return v.isoformat()
            if isinstance(v, bool):
                return 1 if v else 0
            return v

        def __eq__(self, other):
            return Expr(f"{self.name} IS NULL") if other is None else Expr(f"{self.name} = ?", (self._val(other),))

        def __ne__(self, other):
            return Expr(f"{self.name} IS NOT NULL") if other is None else Expr(f"{self.name} != ?", (self._val(other),))

        def __lt__(self, other): return Expr(f"{self.name} < ?", (self._val(other),))
        def __le__(self, other): return Expr(f"{self.name} <= ?", (self._val(other),))
        def __gt__(self, other): return Expr(f"{self.name} > ?", (self._val(other),))
        def __ge__(self, other): return Expr(f"{self.name} >= ?", (self._val(other),))
        def ilike(self, pattern): return Expr(f"LOWER({self.name}) LIKE LOWER(?)", (pattern,))
        def asc(self): return f"{self.name} ASC"
        def desc(self): return f"{self.name} DESC"

    class Column:
        def __init__(self, col_type, *args, primary_key=False, unique=False, nullable=True, default=None, onupdate=None, index=False):
            self.col_type = col_type
            self.primary_key = primary_key
            self.default = default
            self.name = None

        def __get__(self, instance, owner):
            return FieldRef(owner, self.name) if instance is None else instance.__dict__.get(self.name)

        def __set__(self, instance, value):
            instance.__dict__[self.name] = value

    class ForeignKey:
        def __init__(self, *args, **kwargs): pass

    class ModelMeta(type):
        def __init__(cls, name, bases, attrs):
            super().__init__(name, bases, attrs)
            if name == "Base":
                return
            cols = {}
            for k, v in attrs.items():
                if isinstance(v, Column):
                    v.name = k
                    cols[k] = v
            cls._columns = cols

    class Base(metaclass=ModelMeta):
        _registry = []

        def __init_subclass__(cls, **kwargs):
            super().__init_subclass__(**kwargs)
            Base._registry.append(cls)

        def __init__(self, **kwargs):
            for k, col in self._columns.items():
                if k in kwargs:
                    setattr(self, k, kwargs[k])
                elif col.default is not None:
                    setattr(self, k, col.default() if callable(col.default) else col.default)
                else:
                    setattr(self, k, None)

    class Metadata:
        def create_all(self, bind=None, checkfirst=True):
            for cls in Base._registry:
                if not hasattr(cls, "__tablename__"):
                    continue
                defs = []
                for k, col in cls._columns.items():
                    t = "INTEGER" if col.col_type in (IntegerType, BooleanType) else ("REAL" if col.col_type is FloatType else "TEXT")
                    defs.append(f"{k} INTEGER PRIMARY KEY AUTOINCREMENT" if col.primary_key else f"{k} {t}")
                bind.conn.execute(f"CREATE TABLE IF NOT EXISTS {cls.__tablename__} ({', '.join(defs)})")
            bind.conn.commit()

    Base.metadata = Metadata()

    class Engine:
        def __init__(self):
            self.conn = sqlite3.connect(":memory:", check_same_thread=False)
            self.conn.row_factory = sqlite3.Row

    def _hydrate(cls, row):
        obj = cls()
        for k, col in cls._columns.items():
            val = row[k]
            if val is not None:
                if col.col_type is BooleanType:
                    val = bool(val)
                elif col.col_type is DateType and isinstance(val, str):
                    val = date.fromisoformat(val[:10])
                elif col.col_type is DateTimeType and isinstance(val, str):
                    val = datetime.fromisoformat(val)
            setattr(obj, k, val)
        return obj

    class Query:
        def __init__(self, session, model):
            self.session, self.model, self._wheres, self._params, self._order, self._limit, self._offset = session, model, [], [], None, None, None

        def filter(self, *exprs):
            for e in exprs:
                if isinstance(e, Expr):
                    self._wheres.append(f"({e.sql})")
                    self._params.extend(e.params)
            return self

        def order_by(self, o): self._order = o; return self
        def limit(self, n): self._limit = n; return self
        def offset(self, n): self._offset = n; return self

        def all(self):
            sql = f"SELECT * FROM {self.model.__tablename__}"
            if self._wheres: sql += " WHERE " + " AND ".join(self._wheres)
            if self._order: sql += f" ORDER BY {self._order}"
            if self._limit is not None: sql += f" LIMIT {int(self._limit)}"
            if self._offset is not None: sql += f" OFFSET {int(self._offset)}"
            rows = self.session.conn.execute(sql, tuple(self._params)).fetchall()
            objs = [_hydrate(self.model, r) for r in rows]
            for o in objs:
                if o not in self.session._pending:
                    self.session._pending.append(o)
            return objs

        def first(self):
            self._limit = 1
            rows = self.all()
            return rows[0] if rows else None

        def count(self):
            sql = f"SELECT COUNT(*) AS cnt FROM {self.model.__tablename__}"
            if self._wheres: sql += " WHERE " + " AND ".join(self._wheres)
            return int(self.session.conn.execute(sql, tuple(self._params)).fetchone()["cnt"])

        def delete(self, synchronize_session=False):
            sql = f"DELETE FROM {self.model.__tablename__}"
            if self._wheres: sql += " WHERE " + " AND ".join(self._wheres)
            return self.session.conn.execute(sql, tuple(self._params)).rowcount

    class Session:
        def __init__(self, bind):
            self.conn = bind.conn
            self._pending = []

        def query(self, model): return Query(self, model)
        def add(self, obj):
            if obj not in self._pending: self._pending.append(obj)
        def add_all(self, objs):
            for o in objs: self.add(o)
        def delete(self, obj):
            if getattr(obj, "id", None) is not None:
                self.conn.execute(f"DELETE FROM {obj.__tablename__} WHERE id=?", (obj.id,))

        def _ser(self, v):
            if isinstance(v, (date, datetime)): return v.isoformat()
            if isinstance(v, bool): return 1 if v else 0
            return v

        def flush(self):
            for obj in list(self._pending):
                cols = [k for k in obj._columns if k != "id"]
                vals = [self._ser(getattr(obj, k)) for k in cols]
                if getattr(obj, "id", None) is None:
                    cur = self.conn.execute(f"INSERT INTO {obj.__tablename__} ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})", tuple(vals))
                    obj.id = cur.lastrowid
                else:
                    self.conn.execute(f"UPDATE {obj.__tablename__} SET {','.join(f'{k}=?' for k in cols)} WHERE id=?", tuple(vals + [obj.id]))
            self._pending.clear()

        def commit(self): self.flush(); self.conn.commit()
        def refresh(self, obj):
            row = self.conn.execute(f"SELECT * FROM {obj.__tablename__} WHERE id=?", (obj.id,)).fetchone()
            if row:
                fresh = _hydrate(type(obj), row)
                for k in obj._columns: setattr(obj, k, getattr(fresh, k))
        def execute(self, s): return self.conn.execute(str(s))
        def close(self): pass

    sa.Boolean, sa.Column, sa.Date, sa.DateTime, sa.Float, sa.ForeignKey, sa.Integer, sa.String, sa.Text = BooleanType, Column, DateType, DateTimeType, FloatType, ForeignKey, IntegerType, StringType, TextType
    sa.create_engine = lambda *a, **kw: Engine()
    sa.text = lambda s: s
    sa_orm.Session, sa_orm.declarative_base, sa_orm.relationship = Session, (lambda: Base), (lambda *a, **kw: None)
    sa_orm.sessionmaker = lambda autocommit=False, autoflush=False, bind=None: (lambda: Session(bind))
    sys.modules["sqlalchemy"] = sa
    sys.modules["sqlalchemy.orm"] = sa_orm


if __name__ == "__main__":
    try:
        importlib.import_module("sqlalchemy")
    except ImportError:
        install_sqlite_sqlalchemy_shim()
    suite = unittest.defaultTestLoader.discover(os.path.dirname(__file__), pattern="test_*.py")
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)

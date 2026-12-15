"""Trusted adapter-only accounting; no HTTP endpoint accepts settlement receipts."""
import json
from contextlib import nullcontext
from .core import digest, uid
from .domain import LifeError, canonical, valid_day


class Ledger:
    def __init__(self, core): self.core = core

    def reserve(self, request_id, day, amounts, request, *, _db=None):
        valid_day(day)
        self._amounts(amounts)
        h = digest([day, amounts, request])
        with (nullcontext(_db) if _db is not None else self.core.store.transaction()) as db:
            old = db.execute('SELECT * FROM requests WHERE id=?', (request_id,)).fetchone()
            if old:
                if old['input_hash'] != h: raise LifeError('IDEMPOTENCY_CONFLICT', '请求内容冲突', 409)
                return dict(old)
            db.execute('INSERT OR IGNORE INTO budgets(day) VALUES(?)', (day,))
            b = dict(db.execute('SELECT * FROM budgets WHERE day=?', (day,)).fetchone())
            p = self.core._profile(db)
            for key in ('cost', 'seconds', 'calls'):
                if b['used_' + key] + b['held_' + key] + amounts[key] > p['max_' + key]:
                    raise LifeError('BUDGET_EXCEEDED', '超出硬预算', 409)
            db.execute('UPDATE budgets SET held_cost=held_cost+?,held_seconds=held_seconds+?,held_calls=held_calls+? WHERE day=?',
                       (amounts['cost'], amounts['seconds'], amounts['calls'], day))
            db.execute('INSERT INTO requests(id,day,status,reserved_cost,reserved_seconds,reserved_calls,input_hash,created_at) VALUES(?,?,\'reserved\',?,?,?,?,?)',
                       (request_id, day, amounts['cost'], amounts['seconds'], amounts['calls'], h, self.core.clock()))
            return dict(db.execute('SELECT * FROM requests WHERE id=?', (request_id,)).fetchone())

    @staticmethod
    def _amounts(amounts):
        if set(amounts) != {'cost', 'seconds', 'calls'} or any(type(v) is not int or v < 0 for v in amounts.values()):
            raise LifeError('INVALID_USAGE', '用量必须为非负整数')

    def settle(self, request_id, status, actual, *, details=None, _db=None):
        if status not in ('completed', 'partial', 'failed', 'not_connected', 'unknown'):
            raise LifeError('INVALID_RESULT', '结算状态无效')
        self._amounts(actual)
        if status in ('not_connected', 'unknown') and any(actual.values()):
            raise LifeError('INVALID_USAGE', '未调用或结果未知时不可伪造消耗')
        body = {'status': status, 'actual': actual}
        if details is not None: body['details'] = details
        with (nullcontext(_db) if _db is not None else self.core.store.transaction()) as db:
            r = db.execute('SELECT * FROM requests WHERE id=?', (request_id,)).fetchone()
            if not r: raise LifeError('NOT_FOUND', '请求不存在', 404)
            old = db.execute('SELECT payload FROM receipts WHERE request_id=?', (request_id,)).fetchone()
            if old:
                if json.loads(old[0]) != body: raise LifeError('SETTLED', '已结算，不能改写', 409)
                return body
            if status == 'unknown':
                db.execute("UPDATE requests SET status='unknown' WHERE id=?", (request_id,))
                return body  # Keep reservation until a trusted reconciliation result arrives.
            if any(actual[k] > r['reserved_' + k] for k in actual):
                raise LifeError('RESERVATION_EXCEEDED', '结果超出预留，保持冻结等待核对', 409)
            db.execute('UPDATE budgets SET held_cost=held_cost-?,held_seconds=held_seconds-?,held_calls=held_calls-?,used_cost=used_cost+?,used_seconds=used_seconds+?,used_calls=used_calls+? WHERE day=?',
                       (r['reserved_cost'], r['reserved_seconds'], r['reserved_calls'], actual['cost'], actual['seconds'], actual['calls'], r['day']))
            db.execute('UPDATE requests SET status=?,actual_cost=?,actual_seconds=?,actual_calls=? WHERE id=?',
                       (status, actual['cost'], actual['seconds'], actual['calls'], request_id))
            db.execute('INSERT INTO receipts VALUES(?,?,?,?)', (uid(), request_id, canonical(body), self.core.clock()))
            return body

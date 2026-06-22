#!/usr/bin/env python3
import sqlite3
import json
import os
import re
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'workshop.db')
STATIC_DIR = os.path.dirname(os.path.abspath(__file__))

LEVELS = ['新手', '初级', '中级', '高级']
WOOD_TYPES = ['松木', '柏木', '榆木', '核桃木', '樱桃木', '其他']
WOOD_UNITS = ['块', '根', '张']
DIRECTIONS = ['家具', '木雕', '榫卯', '小件工艺']


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS wood (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity >= 0),
            unit TEXT NOT NULL,
            price INTEGER NOT NULL CHECK(price >= 0)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT NOT NULL,
            phone TEXT,
            direction TEXT NOT NULL,
            level TEXT NOT NULL
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS work (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            finish_date TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (student_id) REFERENCES student(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS work_wood (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            work_id INTEGER NOT NULL,
            wood_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            FOREIGN KEY (work_id) REFERENCES work(id),
            FOREIGN KEY (wood_id) REFERENCES wood(id)
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS promotion (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            old_level TEXT NOT NULL,
            new_level TEXT NOT NULL,
            date TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (student_id) REFERENCES student(id)
        )
    ''')
    conn.commit()
    conn.close()


def json_response(handler, status, data):
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.end_headers()
    handler.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))


def read_body(handler):
    content_length = int(handler.headers.get('Content-Length', 0))
    if content_length == 0:
        return {}
    body = handler.rfile.read(content_length)
    return json.loads(body.decode('utf-8'))


class WorkshopHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/' or path == '/index.html':
            self.serve_static('index.html')
            return

        if path == '/api/woods':
            self.list_woods()
        elif path == '/api/students':
            self.list_students()
        elif path == '/api/works':
            self.list_works()
        elif path == '/api/stats/monthly-wood-consumption':
            self.monthly_wood_consumption()
        elif re.match(r'^/api/students/\d+/works$', path):
            student_id = int(path.split('/')[3])
            self.student_works(student_id)
        elif re.match(r'^/api/students/\d+/wood-consumption$', path):
            student_id = int(path.split('/')[3])
            self.student_wood_consumption(student_id)
        else:
            json_response(self, 404, {'error': 'Not Found'})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/api/woods':
            self.add_wood()
        elif path == '/api/students':
            self.add_student()
        elif path == '/api/works':
            self.add_work()
        elif re.match(r'^/api/students/\d+/promote$', path):
            student_id = int(path.split('/')[3])
            self.promote_student(student_id)
        else:
            json_response(self, 404, {'error': 'Not Found'})

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if re.match(r'^/api/woods/\d+$', path):
            wood_id = int(path.split('/')[3])
            self.update_wood(wood_id)
        elif re.match(r'^/api/students/\d+$', path):
            student_id = int(path.split('/')[3])
            self.update_student(student_id)
        else:
            json_response(self, 404, {'error': 'Not Found'})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if re.match(r'^/api/woods/\d+$', path):
            wood_id = int(path.split('/')[3])
            self.delete_wood(wood_id)
        elif re.match(r'^/api/students/\d+$', path):
            student_id = int(path.split('/')[3])
            self.delete_student(student_id)
        else:
            json_response(self, 404, {'error': 'Not Found'})

    def serve_static(self, filename):
        filepath = os.path.join(STATIC_DIR, filename)
        if not os.path.isfile(filepath):
            json_response(self, 404, {'error': 'Not Found'})
            return
        with open(filepath, 'rb') as f:
            content = f.read()
        self.send_response(200)
        if filename.endswith('.html'):
            self.send_header('Content-Type', 'text/html; charset=utf-8')
        elif filename.endswith('.css'):
            self.send_header('Content-Type', 'text/css; charset=utf-8')
        elif filename.endswith('.js'):
            self.send_header('Content-Type', 'application/javascript; charset=utf-8')
        self.end_headers()
        self.wfile.write(content)

    def list_woods(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM wood ORDER BY id DESC')
        rows = c.fetchall()
        conn.close()
        woods = [dict(row) for row in rows]
        json_response(self, 200, woods)

    def add_wood(self):
        data = read_body(self)
        name = data.get('name', '').strip()
        wood_type = data.get('type', '').strip()
        quantity = int(data.get('quantity', 0))
        unit = data.get('unit', '').strip()
        price = int(data.get('price', 0))

        if not name or wood_type not in WOOD_TYPES or quantity < 0 or unit not in WOOD_UNITS or price < 0:
            json_response(self, 400, {'error': '参数无效'})
            return

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO wood (name, type, quantity, unit, price) VALUES (?, ?, ?, ?, ?)',
                  (name, wood_type, quantity, unit, price))
        conn.commit()
        wood_id = c.lastrowid
        conn.close()
        json_response(self, 201, {'id': wood_id})

    def update_wood(self, wood_id):
        data = read_body(self)
        name = data.get('name', '').strip()
        wood_type = data.get('type', '').strip()
        quantity = int(data.get('quantity', 0))
        unit = data.get('unit', '').strip()
        price = int(data.get('price', 0))

        if not name or wood_type not in WOOD_TYPES or quantity < 0 or unit not in WOOD_UNITS or price < 0:
            json_response(self, 400, {'error': '参数无效'})
            return

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('UPDATE wood SET name=?, type=?, quantity=?, unit=?, price=? WHERE id=?',
                  (name, wood_type, quantity, unit, price, wood_id))
        conn.commit()
        changed = c.rowcount
        conn.close()
        if changed == 0:
            json_response(self, 404, {'error': '木料不存在'})
        else:
            json_response(self, 200, {'ok': True})

    def delete_wood(self, wood_id):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('DELETE FROM wood WHERE id=?', (wood_id,))
        conn.commit()
        changed = c.rowcount
        conn.close()
        if changed == 0:
            json_response(self, 404, {'error': '木料不存在'})
        else:
            json_response(self, 200, {'ok': True})

    def list_students(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM student ORDER BY id DESC')
        rows = c.fetchall()
        conn.close()
        students = [dict(row) for row in rows]
        json_response(self, 200, students)

    def add_student(self):
        data = read_body(self)
        nickname = data.get('nickname', '').strip()
        phone = data.get('phone', '').strip()
        direction = data.get('direction', '').strip()
        level = data.get('level', '').strip()

        if not nickname or direction not in DIRECTIONS or level not in LEVELS:
            json_response(self, 400, {'error': '参数无效'})
            return

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO student (nickname, phone, direction, level) VALUES (?, ?, ?, ?)',
                  (nickname, phone, direction, level))
        conn.commit()
        student_id = c.lastrowid
        conn.close()
        json_response(self, 201, {'id': student_id})

    def update_student(self, student_id):
        data = read_body(self)
        nickname = data.get('nickname', '').strip()
        phone = data.get('phone', '').strip()
        direction = data.get('direction', '').strip()
        level = data.get('level', '').strip()

        if not nickname or direction not in DIRECTIONS or level not in LEVELS:
            json_response(self, 400, {'error': '参数无效'})
            return

        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('UPDATE student SET nickname=?, phone=?, direction=?, level=? WHERE id=?',
                  (nickname, phone, direction, level, student_id))
        conn.commit()
        changed = c.rowcount
        conn.close()
        if changed == 0:
            json_response(self, 404, {'error': '学员不存在'})
        else:
            json_response(self, 200, {'ok': True})

    def delete_student(self, student_id):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('DELETE FROM student WHERE id=?', (student_id,))
        conn.commit()
        changed = c.rowcount
        conn.close()
        if changed == 0:
            json_response(self, 404, {'error': '学员不存在'})
        else:
            json_response(self, 200, {'ok': True})

    def list_works(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('''
            SELECT w.*, s.nickname as student_name
            FROM work w
            JOIN student s ON w.student_id = s.id
            ORDER BY w.id DESC
        ''')
        works = [dict(row) for row in c.fetchall()]
        for work in works:
            c.execute('''
                SELECT ww.*, wd.name as wood_name, wd.unit as wood_unit
                FROM work_wood ww
                JOIN wood wd ON ww.wood_id = wd.id
                WHERE ww.work_id = ?
            ''', (work['id'],))
            work['woods'] = [dict(row) for row in c.fetchall()]
        conn.close()
        json_response(self, 200, works)

    def add_work(self):
        data = read_body(self)
        student_id = int(data.get('student_id', 0))
        name = data.get('name', '').strip()
        finish_date = data.get('finish_date', '').strip()
        woods = data.get('woods', [])

        if not student_id or not name or not finish_date or not woods:
            json_response(self, 400, {'error': '参数无效'})
            return

        for w in woods:
            if 'wood_id' not in w or 'quantity' not in w or int(w['quantity']) <= 0:
                json_response(self, 400, {'error': '木料参数无效'})
                return

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        c.execute('SELECT id FROM student WHERE id=?', (student_id,))
        if not c.fetchone():
            conn.close()
            json_response(self, 400, {'error': '学员不存在'})
            return

        short_woods = []
        for w in woods:
            wood_id = int(w['wood_id'])
            qty = int(w['quantity'])
            c.execute('SELECT name, quantity, unit FROM wood WHERE id=?', (wood_id,))
            row = c.fetchone()
            if not row:
                conn.close()
                json_response(self, 400, {'error': f'木料ID {wood_id} 不存在'})
                return
            if row['quantity'] < qty:
                short_woods.append({
                    'id': wood_id,
                    'name': row['name'],
                    'unit': row['unit'],
                    'available': row['quantity'],
                    'needed': qty
                })

        if short_woods:
            conn.close()
            json_response(self, 400, {'error': '木料库存不足', 'shortage': short_woods})
            return

        try:
            c.execute('INSERT INTO work (student_id, name, finish_date) VALUES (?, ?, ?)',
                      (student_id, name, finish_date))
            work_id = c.lastrowid

            for w in woods:
                wood_id = int(w['wood_id'])
                qty = int(w['quantity'])
                c.execute('INSERT INTO work_wood (work_id, wood_id, quantity) VALUES (?, ?, ?)',
                          (work_id, wood_id, qty))
                c.execute('UPDATE wood SET quantity = quantity - ? WHERE id=?',
                          (qty, wood_id))

            conn.commit()
            conn.close()
            json_response(self, 201, {'id': work_id})
        except Exception as e:
            conn.rollback()
            conn.close()
            json_response(self, 500, {'error': str(e)})

    def promote_student(self, student_id):
        data = read_body(self)
        new_level = data.get('new_level', '').strip()

        if new_level not in LEVELS:
            json_response(self, 400, {'error': '等级无效'})
            return

        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        c.execute('SELECT * FROM student WHERE id=?', (student_id,))
        student = c.fetchone()
        if not student:
            conn.close()
            json_response(self, 404, {'error': '学员不存在'})
            return

        old_level = student['level']
        old_idx = LEVELS.index(old_level)
        new_idx = LEVELS.index(new_level)

        if new_idx <= old_idx:
            conn.close()
            json_response(self, 400, {'error': '只能向更高等级晋升'})
            return

        try:
            c.execute('INSERT INTO promotion (student_id, old_level, new_level) VALUES (?, ?, ?)',
                      (student_id, old_level, new_level))
            c.execute('UPDATE student SET level=? WHERE id=?', (new_level, student_id))
            conn.commit()
            conn.close()
            json_response(self, 200, {'ok': True})
        except Exception as e:
            conn.rollback()
            conn.close()
            json_response(self, 500, {'error': str(e)})

    def student_works(self, student_id):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT id, nickname, level FROM student WHERE id=?', (student_id,))
        student = c.fetchone()
        if not student:
            conn.close()
            json_response(self, 404, {'error': '学员不存在'})
            return

        c.execute('''
            SELECT * FROM work WHERE student_id = ? ORDER BY finish_date DESC
        ''', (student_id,))
        works = [dict(row) for row in c.fetchall()]
        for work in works:
            c.execute('''
                SELECT ww.*, wd.name as wood_name, wd.unit as wood_unit
                FROM work_wood ww
                JOIN wood wd ON ww.wood_id = wd.id
                WHERE ww.work_id = ?
            ''', (work['id'],))
            work['woods'] = [dict(row) for row in c.fetchall()]
        conn.close()
        json_response(self, 200, {'student': dict(student), 'works': works})

    def student_wood_consumption(self, student_id):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT id, nickname FROM student WHERE id=?', (student_id,))
        student = c.fetchone()
        if not student:
            conn.close()
            json_response(self, 404, {'error': '学员不存在'})
            return

        c.execute('''
            SELECT wd.id, wd.name, wd.unit, SUM(ww.quantity) as total_quantity
            FROM work_wood ww
            JOIN work w ON ww.work_id = w.id
            JOIN wood wd ON ww.wood_id = wd.id
            WHERE w.student_id = ?
            GROUP BY wd.id, wd.name, wd.unit
            ORDER BY total_quantity DESC
        ''', (student_id,))
        consumption = [dict(row) for row in c.fetchall()]
        conn.close()
        json_response(self, 200, {'student': dict(student), 'consumption': consumption})

    def monthly_wood_consumption(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        now = datetime.now()
        month_start = now.strftime('%Y-%m-01')
        next_month = (now.replace(day=28) + __import__('datetime').timedelta(days=4)).replace(day=1)
        month_end = next_month.strftime('%Y-%m-%d')

        c.execute('''
            SELECT wd.type as wood_type, SUM(ww.quantity) as total_quantity
            FROM work_wood ww
            JOIN work w ON ww.work_id = w.id
            JOIN wood wd ON ww.wood_id = wd.id
            WHERE w.finish_date >= ? AND w.finish_date < ?
            GROUP BY wd.type
            ORDER BY total_quantity DESC
        ''', (month_start, month_end))
        stats = [dict(row) for row in c.fetchall()]
        conn.close()
        json_response(self, 200, {'month': now.strftime('%Y-%m'), 'stats': stats})

    def log_message(self, format, *args):
        pass


def main():
    init_db()
    server = HTTPServer(('localhost', 6284), WorkshopHandler)
    print('木工坊管理系统已启动: http://localhost:6284')
    print('按 Ctrl+C 停止服务')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\n服务已停止')
        server.server_close()


if __name__ == '__main__':
    main()

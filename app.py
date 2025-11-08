from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# إعدادات قاعدة البيانات
database_url = os.environ.get('DATABASE_URL')
if database_url and database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = database_url or 'sqlite:///mahsuli.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# نماذج قاعدة البيانات
class Record(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(50), nullable=False)
    date = db.Column(db.String(20), nullable=False)
    day = db.Column(db.String(20))
    product = db.Column(db.String(100))
    buyer = db.Column(db.String(100))
    unit = db.Column(db.String(50))
    quantity = db.Column(db.Float, nullable=False)
    price = db.Column(db.Float)
    total = db.Column(db.Float, nullable=False)
    accounted = db.Column(db.String(20))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'section': self.section,
            'date': self.date,
            'day': self.day,
            'product': self.product,
            'buyer': self.buyer,
            'unit': self.unit,
            'quantity': self.quantity,
            'price': self.price,
            'total': self.total,
            'accounted': self.accounted,
            'notes': self.notes
        }

class Advance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(200))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date,
            'amount': self.amount,
            'reason': self.reason,
            'notes': self.notes
        }

class Settings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    
    def to_dict(self):
        return {
            'key': self.key,
            'value': self.value
        }

# إنشاء الجداول
with app.app_context():
    db.create_all()

# ==================== API Endpoints ====================

# الصفحة الرئيسية
@app.route('/')
def index():
    return jsonify({
        'message': 'محصولي API - نظام إدارة المحاصيل',
        'version': '1.0',
        'status': 'running'
    })

# ========== السجلات ==========

# الحصول على جميع السجلات
@app.route('/api/records', methods=['GET'])
def get_records():
    section = request.args.get('section')
    if section:
        records = Record.query.filter_by(section=section).order_by(Record.created_at.desc()).all()
    else:
        records = Record.query.order_by(Record.created_at.desc()).all()
    return jsonify([r.to_dict() for r in records])

# إضافة سجل جديد
@app.route('/api/records', methods=['POST'])
def add_record():
    data = request.json
    record = Record(
        section=data['section'],
        date=data['date'],
        day=data.get('day'),
        product=data.get('product'),
        buyer=data.get('buyer'),
        unit=data.get('unit'),
        quantity=data['quantity'],
        price=data.get('price'),
        total=data['total'],
        accounted=data.get('accounted', 'باقي'),
        notes=data.get('notes')
    )
    db.session.add(record)
    db.session.commit()
    return jsonify(record.to_dict()), 201

# حذف سجل
@app.route('/api/records/<int:record_id>', methods=['DELETE'])
def delete_record(record_id):
    record = Record.query.get_or_404(record_id)
    db.session.delete(record)
    db.session.commit()
    return jsonify({'message': 'تم الحذف بنجاح'}), 200

# ========== السلف ==========

# الحصول على جميع السلف
@app.route('/api/advances', methods=['GET'])
def get_advances():
    advances = Advance.query.order_by(Advance.created_at.desc()).all()
    return jsonify([a.to_dict() for a in advances])

# إضافة سلفة جديدة
@app.route('/api/advances', methods=['POST'])
def add_advance():
    data = request.json
    advance = Advance(
        date=data['date'],
        amount=data['amount'],
        reason=data.get('reason'),
        notes=data.get('notes')
    )
    db.session.add(advance)
    db.session.commit()
    return jsonify(advance.to_dict()), 201

# حذف سلفة
@app.route('/api/advances/<int:advance_id>', methods=['DELETE'])
def delete_advance(advance_id):
    advance = Advance.query.get_or_404(advance_id)
    db.session.delete(advance)
    db.session.commit()
    return jsonify({'message': 'تم الحذف بنجاح'}), 200

# ========== الإعدادات ==========

# الحصول على الإعدادات
@app.route('/api/settings', methods=['GET'])
def get_settings():
    settings = Settings.query.all()
    result = {}
    for s in settings:
        result[s.key] = s.value
    
    # إعدادات افتراضية
    if not result:
        return jsonify({
            'motez_name': 'معتز',
            'waleed_name': 'وليد',
            'worker_ratio': '0.333',
            'products': 'بندورة,خيار,بازيلا'
        })
    return jsonify(result)

# تحديث الإعدادات
@app.route('/api/settings', methods=['POST'])
def update_settings():
    data = request.json
    for key, value in data.items():
        setting = Settings.query.filter_by(key=key).first()
        if setting:
            setting.value = str(value)
        else:
            setting = Settings(key=key, value=str(value))
            db.session.add(setting)
    db.session.commit()
    return jsonify({'message': 'تم حفظ الإعدادات'}), 200

# ========== الإحصائيات ==========

@app.route('/api/stats', methods=['GET'])
def get_stats():
    total_records = Record.query.count()
    total_advances = Advance.query.count()
    
    motez_records = Record.query.filter_by(section='motez').all()
    waleed_records = Record.query.filter_by(section='waleed').all()
    
    motez_total = sum(r.total for r in motez_records)
    waleed_total = sum(r.total for r in waleed_records)
    
    advances_total = sum(a.amount for a in Advance.query.all())
    
    return jsonify({
        'total_records': total_records,
        'total_advances': total_advances,
        'motez_total': motez_total,
        'waleed_total': waleed_total,
        'advances_total': advances_total
    })

# تشغيل التطبيق
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
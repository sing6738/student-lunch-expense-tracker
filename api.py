from collections import defaultdict, deque
from decimal import Decimal
from functools import wraps
import calendar
import csv
import datetime
import io
import re
import secrets
import threading
import time

import jwt
from flask import Blueprint, request, jsonify, current_app, Response
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload
from werkzeug.security import check_password_hash

from models import (
    db,
    User,
    Expense,
    Restaurant,
    Menu,
    MonthlyBudget,
    OnlineOrder,
    TelegramLink,
    TelegramLinkCode,
    LEGACY_TO_CANONICAL_CATEGORY,
    MAX_MONEY_VALUE,
    SYSTEM_RESTAURANT_NAMES,
    ZERO_MONEY,
    bangkok_today,
    utc_now,
    normalize_category,
    category_filter_values,
    to_decimal,
    to_money_float,
)

api_bp = Blueprint('api', __name__, url_prefix='/api')

MAX_PER_PAGE = 100
MAX_BATCH_SIZE = 50
MIN_PASSWORD_LENGTH = 6
CSV_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')
EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
SYSTEM_RESTAURANT_NAMES_LOWER = {name.lower() for name in SYSTEM_RESTAURANT_NAMES}
CSV_CATEGORY_LABELS = {
    'rice': 'ข้าว/อาหารจานเดียว',
    'noodle': 'ก๋วยเตี๋ยว/เส้น',
    'snack': 'ของว่าง/ขนม',
    'drink': 'เครื่องดื่ม',
    'fruit': 'ผลไม้',
    'online': 'สั่งของออนไลน์',
    'other': 'อื่นๆ',
}

# Lightweight thread-safe sliding-window rate limiter for auth endpoints
_rate_limit_lock = threading.Lock()
_rate_limit_buckets: dict[str, deque[float]] = defaultdict(deque)
_rate_limit_last_prune = 0.0
AUTH_RATE_LIMIT_MAX = 15
AUTH_RATE_LIMIT_WINDOW_SECONDS = 60

ORDER_STATUS_MAP = {
    'ordered': 'ordered',
    'สั่งซื้อแล้ว': 'ordered',
    'สั่งแล้ว': 'ordered',
    'shipping': 'shipping',
    'กำลังจัดส่ง': 'shipping',
    'กำลังส่ง': 'shipping',
    'delivered': 'delivered',
    'ส่งถึงแล้ว': 'delivered',
    'ได้รับแล้ว': 'delivered',
    'cancelled': 'cancelled',
    'ยกเลิก': 'cancelled',
}


def get_jwt_secret():
    return current_app.config.get('JWT_SECRET_KEY', 'change-this-jwt-secret-in-production')


def _error(code, message, status=400):
    return jsonify({"success": False, "error": {"code": code, "message": message}}), status


def _invalidate_menu_cache():
    try:
        from app import _invalidate_menu_cache as _clear
        _clear()
    except Exception:
        pass


def _is_system_restaurant_name(name: str | None) -> bool:
    return (name or '').strip().lower() in SYSTEM_RESTAURANT_NAMES_LOWER


def _rate_limit_auth(scope: str, limit: int = AUTH_RATE_LIMIT_MAX, window: int = AUTH_RATE_LIMIT_WINDOW_SECONDS):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            global _rate_limit_last_prune
            if current_app.config.get('TESTING') or not current_app.config.get('RATE_LIMIT_ENABLED', True):
                return f(*args, **kwargs)
            forwarded = request.headers.get('X-Forwarded-For', '')
            ip = (forwarded.split(',')[0].strip() if forwarded else request.remote_addr) or 'unknown'
            key = f"{scope}:{ip}"
            now = time.monotonic()
            with _rate_limit_lock:
                if len(_rate_limit_buckets) > 512 or now - _rate_limit_last_prune >= window:
                    stale_keys = [
                        k for k, dq in _rate_limit_buckets.items()
                        if not dq or now - dq[-1] > window
                    ]
                    for k in stale_keys:
                        _rate_limit_buckets.pop(k, None)
                    _rate_limit_last_prune = now
                bucket = _rate_limit_buckets[key]
                while bucket and now - bucket[0] > window:
                    bucket.popleft()
                if len(bucket) >= limit:
                    return _error("RATE_LIMITED", "คำขอมากเกินไป กรุณารอสักครู่แล้วลองใหม่อีกครั้ง", 429)
                bucket.append(now)
            return f(*args, **kwargs)
        return wrapped
    return decorator


def _get_json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, _error("VALIDATION_ERROR", "รูปแบบข้อมูล JSON ไม่ถูกต้อง", 400)
    return data, None


def _issue_token(user_id):
    expiry_hours = current_app.config.get('JWT_EXPIRY_HOURS', 24)
    now = utc_now()
    return jwt.encode({
        'user_id': user_id,
        'iat': now,
        'exp': now + datetime.timedelta(hours=expiry_hours),
    }, get_jwt_secret(), algorithm="HS256")


def _parse_int(value):
    if isinstance(value, bool):
        raise ValueError("boolean is not a valid integer")
    return int(value)


def _parse_text(value, field_label, max_len, *, required=False):
    if value is None:
        if required:
            return None, f"กรุณาระบุ{field_label}"
        return None, None
    if not isinstance(value, str):
        return None, f"{field_label}ต้องเป็นข้อความ"
    cleaned = value.strip()
    if not cleaned:
        if required:
            return None, f"กรุณาระบุ{field_label}"
        return None, None
    if len(cleaned) > max_len:
        return None, f"{field_label}ต้องไม่เกิน {max_len} ตัวอักษร"
    return cleaned, None


def _parse_money(value, field_label, *, allow_zero=True, allow_none=False):
    if value is None or value == '':
        if allow_none:
            return None, None
        return None, f"กรุณาระบุ{field_label}"
    if isinstance(value, bool):
        return None, f"{field_label}ต้องเป็นตัวเลขที่ถูกต้อง"
    try:
        parsed = to_decimal(value)
    except (TypeError, ValueError):
        return None, f"{field_label}ต้องเป็นตัวเลขที่ถูกต้อง"
    if allow_zero:
        if parsed < ZERO_MONEY:
            return None, f"{field_label}ต้องไม่ติดลบ"
    else:
        if parsed <= ZERO_MONEY:
            return None, f"{field_label}ต้องมากกว่า 0"
    if abs(parsed) > MAX_MONEY_VALUE:
        return None, f"{field_label}มีค่าเกินขีดจำกัด"
    return parsed, None


_parse_float = _parse_money


def _parse_date(value, field_label="วันที่"):
    if not isinstance(value, str) or not value.strip():
        return None, f"กรุณาระบุ{field_label}"
    try:
        return datetime.datetime.strptime(value.strip(), '%Y-%m-%d').date(), None
    except ValueError:
        return None, f"รูปแบบ{field_label}ไม่ถูกต้อง (ต้องเป็น YYYY-MM-DD)"


def _parse_year_month(year_raw, month_raw):
    try:
        year = _parse_int(year_raw)
        month = _parse_int(month_raw)
    except (TypeError, ValueError):
        return None, None, "ปีหรือเดือนต้องเป็นตัวเลขที่ถูกต้อง"
    if not (1900 <= year <= 2100):
        return None, None, "ปีต้องอยู่ระหว่าง 1900 ถึง 2100"
    if not (1 <= month <= 12):
        return None, None, "เดือนต้องอยู่ระหว่าง 1 ถึง 12"
    return year, month, None


def _resolve_analytics_range(args, default_days=None, default_month=False):
    """Resolve start_date, end_date from ?year=&month= or ?days=N."""
    today = bangkok_today()
    year_raw = args.get('year')
    month_raw = args.get('month')
    if year_raw is not None and month_raw is not None:
        year, month, err = _parse_year_month(year_raw, month_raw)
        if err:
            return None, None, err
        _, last_day = calendar.monthrange(year, month)
        return datetime.date(year, month, 1), datetime.date(year, month, last_day), None

    days_raw = args.get('days')
    if days_raw is not None:
        try:
            days = _parse_int(days_raw)
        except (TypeError, ValueError):
            return None, None, "จำนวนวันต้องเป็นตัวเลขที่ถูกต้อง"
        days = max(1, min(days, 365))
        return today - datetime.timedelta(days=days - 1), today, None

    if default_month:
        return today.replace(day=1), today, None
    if default_days is not None:
        return today - datetime.timedelta(days=default_days - 1), today, None
    return today.replace(day=1), today, None


def _sanitize_csv_cell(value):
    text = '' if value is None else str(value)
    if text and text[0] in CSV_FORMULA_PREFIXES:
        return "'" + text
    return text


def _normalize_order_status(status: str | None) -> str:
    if not status:
        return 'ordered'
    cleaned = str(status).strip()
    return ORDER_STATUS_MAP.get(cleaned, ORDER_STATUS_MAP.get(cleaned.lower(), 'ordered'))


def _parse_order_status(status, *, allow_empty=True):
    if status is None or (isinstance(status, str) and not status.strip()):
        if allow_empty:
            return 'ordered', None
        return None, "กรุณาระบุสถานะคำสั่งซื้อ"
    if not isinstance(status, str):
        return None, "สถานะคำสั่งซื้อไม่ถูกต้อง"
    cleaned = status.strip()
    mapped = ORDER_STATUS_MAP.get(cleaned, ORDER_STATUS_MAP.get(cleaned.lower()))
    if not mapped:
        return None, "สถานะคำสั่งซื้อไม่ถูกต้อง"
    return mapped, None


def _get_or_create_online_menu() -> Menu:
    online_name = SYSTEM_RESTAURANT_NAMES[0]
    restaurant = Restaurant.query.filter_by(name=online_name).first()
    if not restaurant:
        restaurant = Restaurant(name=online_name)
        db.session.add(restaurant)
        db.session.flush()
    menu = Menu.query.filter_by(restaurant_id=restaurant.id, menu_name=online_name).first()
    if not menu:
        menu = Menu(restaurant_id=restaurant.id, menu_name=online_name, price=ZERO_MONEY)
        db.session.add(menu)
        db.session.flush()
    return menu


def _sync_order_expense(order: OnlineOrder) -> None:
    """Keep linked Expense in sync with OnlineOrder total and cancellation status."""
    total_amount = to_decimal(order.price) + to_decimal(order.shipping_cost)
    status = _normalize_order_status(order.status)
    note_text = f"[{order.platform}] {order.store_name}: {order.item_name}"[:200]

    if status == 'cancelled' or total_amount <= ZERO_MONEY:
        if order.expense_id:
            linked = db.session.get(Expense, order.expense_id)
            order.expense_id = None
            if linked:
                db.session.delete(linked)
        return

    if order.expense_id:
        linked = db.session.get(Expense, order.expense_id)
        if linked and linked.user_id == order.user_id:
            linked.price = total_amount
            linked.expense_date = order.order_date
            linked.category = 'online'
            linked.note = note_text
            return

    online_menu = _get_or_create_online_menu()
    expense = Expense(
        user_id=order.user_id,
        menu_id=online_menu.id,
        price=total_amount,
        category='online',
        expense_date=order.order_date,
        note=note_text,
    )
    db.session.add(expense)
    db.session.flush()
    order.expense_id = expense.id


def _serialize_expense(e):
    return {
        "id": e.id,
        "restaurant_id": e.menu.restaurant_id if e.menu else None,
        "menu_id": e.menu_id,
        "amount": to_money_float(e.price),
        "category": normalize_category(e.category),
        "raw_category": e.category,
        "date": e.expense_date.isoformat(),
        "note": e.note,
        "restaurant": {"id": e.menu.restaurant_id, "name": e.menu.restaurant.name} if e.menu and e.menu.restaurant else None,
        "menu": {"id": e.menu_id, "name": e.menu.menu_name} if e.menu else None,
    }


def _apply_expense_filters(query, args):
    date_from = args.get('date_from', type=str)
    if date_from:
        parsed_from, err = _parse_date(date_from, "วันที่เริ่มต้น")
        if err:
            return None, err
        query = query.filter(Expense.expense_date >= parsed_from)

    date_to = args.get('date_to', type=str)
    if date_to:
        parsed_to, err = _parse_date(date_to, "วันที่สิ้นสุด")
        if err:
            return None, err
        query = query.filter(Expense.expense_date <= parsed_to)

    category = args.get('category', type=str)
    if category and category.strip():
        cleaned_cat = category.strip().lower()
        if cleaned_cat not in LEGACY_TO_CANONICAL_CATEGORY:
            return None, "หมวดหมู่ไม่ถูกต้อง"
        query = query.filter(Expense.category.in_(category_filter_values(cleaned_cat)))

    restaurant_id_raw = args.get('restaurant_id')
    if restaurant_id_raw not in (None, ''):
        try:
            restaurant_id = _parse_int(restaurant_id_raw)
        except (TypeError, ValueError):
            return None, "รหัสร้านอาหารไม่ถูกต้อง"
        query = query.join(Menu, Expense.menu_id == Menu.id).filter(Menu.restaurant_id == restaurant_id)

    return query, None


def _validate_expense_payload(edata, *, partial=False):
    fields = {}

    if not partial or 'menu_id' in edata:
        menu_id_raw = edata.get('menu_id')
        try:
            menu_id = _parse_int(menu_id_raw)
        except (TypeError, ValueError):
            return None, "กรุณาเลือกเมนูอาหารที่ถูกต้อง"
        menu = db.session.get(Menu, menu_id)
        if not menu:
            return None, "ไม่พบเมนูอาหารที่เลือก"
        fields['menu_id'] = menu_id

    if not partial or 'amount' in edata:
        amount, err = _parse_money(edata.get('amount'), "จำนวนเงิน", allow_zero=False)
        if err:
            return None, err
        fields['price'] = amount

    if not partial or 'category' in edata:
        raw_category = edata.get('category')
        if not isinstance(raw_category, str) or not raw_category.strip():
            return None, "กรุณาระบุหมวดหมู่"
        cleaned_cat = raw_category.strip().lower()
        if cleaned_cat not in LEGACY_TO_CANONICAL_CATEGORY:
            return None, "หมวดหมู่ไม่ถูกต้อง"
        fields['category'] = LEGACY_TO_CANONICAL_CATEGORY[cleaned_cat]

    if not partial or 'date' in edata:
        expense_date, err = _parse_date(edata.get('date'), "วันที่")
        if err:
            return None, err
        fields['expense_date'] = expense_date

    if not partial or 'note' in edata:
        raw_note = edata.get('note', '')
        if raw_note is None:
            note = ''
        elif isinstance(raw_note, str):
            note = raw_note.strip()
        else:
            return None, "หมายเหตุต้องเป็นข้อความ"
        if len(note) > 200:
            return None, "หมายเหตุต้องไม่เกิน 200 ตัวอักษร"
        fields['note'] = note

    return fields, None


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization', '')
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0] == 'Bearer':
                token = parts[1]

        if not token:
            return _error("UNAUTHORIZED", "Missing token", 401)

        try:
            data = jwt.decode(token, get_jwt_secret(), algorithms=["HS256"])
            user_id = data.get('user_id')
            if user_id is None or isinstance(user_id, bool):
                return _error("UNAUTHORIZED", "Invalid or expired token", 401)
            current_user = db.session.get(User, user_id)
            if not current_user:
                return _error("UNAUTHORIZED", "Invalid or expired token", 401)
        except jwt.PyJWTError:
            return _error("UNAUTHORIZED", "Invalid or expired token", 401)

        return f(current_user, *args, **kwargs)
    return decorated


@api_bp.route('/auth/login', methods=['POST'])
@_rate_limit_auth('login')
def login():
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    raw_username = data.get('username')
    raw_password = data.get('password')
    username = raw_username.strip() if isinstance(raw_username, str) else ''
    password = raw_password if isinstance(raw_password, str) else ''

    if not username or not password:
        return _error("VALIDATION_ERROR", "กรุณากรอกชื่อผู้ใช้และรหัสผ่าน", 400)

    user = User.query.filter(func.lower(User.username) == username.lower()).first()

    if user and check_password_hash(user.password_hash, password):
        token = _issue_token(user.id)
        return jsonify({
            "success": True,
            "data": {
                "token": token,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "daily_budget": to_money_float(user.daily_budget)
                }
            }
        })

    return _error("UNAUTHORIZED", "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง", 401)


@api_bp.route('/auth/me', methods=['GET'])
@token_required
def get_me(current_user):
    return jsonify({
        "success": True,
        "data": {
            "id": current_user.id,
            "username": current_user.username,
            "daily_budget": to_money_float(current_user.daily_budget)
        }
    })


@api_bp.route('/auth/register', methods=['POST'])
@_rate_limit_auth('register')
def register():
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    username = (data.get('username') or '').strip() if isinstance(data.get('username'), str) else ''
    email = (data.get('email') or '').strip().lower() if isinstance(data.get('email'), str) else ''
    password = data.get('password') if isinstance(data.get('password'), str) else ''

    if not username or not password or not email:
        return _error("VALIDATION_ERROR", "กรุณากรอกข้อมูลให้ครบถ้วน", 400)

    if len(username) < 3 or len(username) > 80:
        return _error("VALIDATION_ERROR", "ชื่อผู้ใช้ต้องมีความยาวระหว่าง 3 ถึง 80 ตัวอักษร", 400)

    if len(email) > 120 or not EMAIL_RE.match(email):
        return _error("VALIDATION_ERROR", "รูปแบบอีเมลไม่ถูกต้อง หรือยาวเกิน 120 ตัวอักษร", 400)

    if len(password) < MIN_PASSWORD_LENGTH:
        return _error("VALIDATION_ERROR", f"รหัสผ่านต้องมีอย่างน้อย {MIN_PASSWORD_LENGTH} ตัวอักษร", 400)

    if User.query.filter(func.lower(User.username) == username.lower()).first():
        return _error("VALIDATION_ERROR", "ชื่อผู้ใช้นี้มีในระบบแล้ว", 400)

    if User.query.filter(func.lower(User.email) == email).first():
        return _error("VALIDATION_ERROR", "อีเมลนี้มีในระบบแล้ว", 400)

    try:
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error("VALIDATION_ERROR", "ชื่อผู้ใช้หรืออีเมลนี้มีในระบบแล้ว", 400)

    return jsonify({"success": True, "message": "สมัครสมาชิกสำเร็จ"}), 201


@api_bp.route('/auth/refresh', methods=['POST'])
@token_required
def refresh_token(current_user):
    token = _issue_token(current_user.id)
    return jsonify({
        "success": True,
        "data": {
            "token": token
        }
    })


@api_bp.route('/auth/logout', methods=['POST'])
@token_required
def logout(current_user):
    return jsonify({"success": True, "message": "ออกจากระบบสำเร็จ"})


# --- Restaurants & Menus CRUD ---

@api_bp.route('/restaurants', methods=['GET'])
@token_required
def get_restaurants(current_user):
    restaurants = (
        Restaurant.query
        .filter(~Restaurant.name.in_(SYSTEM_RESTAURANT_NAMES))
        .order_by(Restaurant.name.asc())
        .all()
    )
    return jsonify({
        "success": True,
        "data": [{"id": r.id, "name": r.name, "is_active": True} for r in restaurants]
    })


@api_bp.route('/restaurants', methods=['POST'])
@token_required
def create_restaurant(current_user):
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    name, err = _parse_text(data.get('name'), "ชื่อร้านอาหาร", 100, required=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)
    if _is_system_restaurant_name(name):
        return _error("FORBIDDEN", "ไม่สามารถใช้ชื่อร้านอาหารของระบบได้", 403)
    if Restaurant.query.filter(func.lower(Restaurant.name) == name.lower()).first():
        return _error("VALIDATION_ERROR", "มีร้านอาหารชื่อนี้อยู่แล้ว", 400)

    try:
        restaurant = Restaurant(name=name)
        db.session.add(restaurant)
        db.session.commit()
        _invalidate_menu_cache()
        return jsonify({
            "success": True,
            "data": {"id": restaurant.id, "name": restaurant.name, "is_active": True}
        }), 201
    except IntegrityError:
        db.session.rollback()
        return _error("VALIDATION_ERROR", "มีร้านอาหารชื่อนี้อยู่แล้ว", 400)
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถเพิ่มร้านอาหารได้", 500)


@api_bp.route('/restaurants/<int:id>', methods=['PUT'])
@token_required
def update_restaurant(current_user, id):
    restaurant = db.session.get(Restaurant, id)
    if not restaurant:
        return _error("NOT_FOUND", "ไม่พบร้านอาหาร", 404)
    if _is_system_restaurant_name(restaurant.name):
        return _error("FORBIDDEN", "ไม่สามารถแก้ไขร้านอาหารของระบบได้", 403)

    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    name, err = _parse_text(data.get('name'), "ชื่อร้านอาหาร", 100, required=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)
    if _is_system_restaurant_name(name):
        return _error("FORBIDDEN", "ไม่สามารถเปลี่ยนชื่อเป็นร้านอาหารของระบบได้", 403)
    dup = Restaurant.query.filter(
        func.lower(Restaurant.name) == name.lower(),
        Restaurant.id != restaurant.id,
    ).first()
    if dup:
        return _error("VALIDATION_ERROR", "มีร้านอาหารชื่อนี้อยู่แล้ว", 400)

    try:
        restaurant.name = name
        db.session.commit()
        _invalidate_menu_cache()
        return jsonify({
            "success": True,
            "data": {"id": restaurant.id, "name": restaurant.name, "is_active": True}
        })
    except IntegrityError:
        db.session.rollback()
        return _error("VALIDATION_ERROR", "มีร้านอาหารชื่อนี้อยู่แล้ว", 400)
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถแก้ไขร้านอาหารได้", 500)


@api_bp.route('/restaurants/<int:id>', methods=['DELETE'])
@token_required
def delete_restaurant(current_user, id):
    restaurant = db.session.get(Restaurant, id)
    if not restaurant:
        return _error("NOT_FOUND", "ไม่พบร้านอาหาร", 404)
    if _is_system_restaurant_name(restaurant.name):
        return _error("FORBIDDEN", "ไม่สามารถลบร้านอาหารของระบบได้", 403)

    has_expense = (
        db.session.query(Expense.id)
        .join(Menu, Expense.menu_id == Menu.id)
        .filter(Menu.restaurant_id == restaurant.id)
        .first()
    )
    if has_expense:
        return _error("CONFLICT", "ไม่สามารถลบร้านอาหารนี้ได้ เนื่องจากมีประวัติรายจ่ายอ้างอิงอยู่", 409)

    try:
        db.session.delete(restaurant)
        db.session.commit()
        _invalidate_menu_cache()
        return jsonify({"success": True, "message": "ลบร้านอาหารสำเร็จ"})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถลบร้านอาหารได้", 500)


@api_bp.route('/restaurants/<int:id>/menus', methods=['GET'])
@token_required
def get_menus(current_user, id):
    restaurant = db.session.get(Restaurant, id)
    if not restaurant:
        return _error("NOT_FOUND", "ไม่พบร้านอาหาร", 404)

    menus = sorted(restaurant.menus, key=lambda m: m.menu_name)
    return jsonify({
        "success": True,
        "data": [
            {
                "id": m.id,
                "restaurant_id": m.restaurant_id,
                "name": m.menu_name,
                "price": to_money_float(m.price),
                "is_active": True,
            }
            for m in menus
        ]
    })


@api_bp.route('/restaurants/<int:id>/menus', methods=['POST'])
@token_required
def create_menu(current_user, id):
    restaurant = db.session.get(Restaurant, id)
    if not restaurant:
        return _error("NOT_FOUND", "ไม่พบร้านอาหาร", 404)
    if _is_system_restaurant_name(restaurant.name):
        return _error("FORBIDDEN", "ไม่สามารถเพิ่มเมนูในร้านอาหารของระบบได้", 403)

    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    raw_name = data.get('name') if data.get('name') not in (None, '') else data.get('menu_name')
    name, err = _parse_text(raw_name, "ชื่อเมนู", 100, required=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    price, err = _parse_money(data.get('price'), "ราคา", allow_zero=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    if Menu.query.filter(
        Menu.restaurant_id == restaurant.id,
        func.lower(Menu.menu_name) == name.lower(),
    ).first():
        return _error("VALIDATION_ERROR", "มีเมนูชื่อนี้ในร้านนี้อยู่แล้ว", 400)

    try:
        menu = Menu(restaurant_id=restaurant.id, menu_name=name, price=price)
        db.session.add(menu)
        db.session.commit()
        _invalidate_menu_cache()
        return jsonify({
            "success": True,
            "data": {
                "id": menu.id,
                "restaurant_id": menu.restaurant_id,
                "name": menu.menu_name,
                "price": to_money_float(menu.price),
                "is_active": True,
            }
        }), 201
    except IntegrityError:
        db.session.rollback()
        return _error("VALIDATION_ERROR", "มีเมนูชื่อนี้ในร้านนี้อยู่แล้ว", 400)
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถเพิ่มเมนูได้", 500)


@api_bp.route('/menus/<int:id>', methods=['GET'])
@token_required
def get_menu(current_user, id):
    m = db.session.get(Menu, id)
    if not m:
        return _error("NOT_FOUND", "ไม่พบเมนู", 404)

    return jsonify({
        "success": True,
        "data": {
            "id": m.id,
            "restaurant_id": m.restaurant_id,
            "name": m.menu_name,
            "price": to_money_float(m.price),
            "is_active": True,
            "restaurant": {"id": m.restaurant.id, "name": m.restaurant.name} if m.restaurant else None
        }
    })


@api_bp.route('/menus/<int:id>', methods=['PUT'])
@token_required
def update_menu(current_user, id):
    m = db.session.get(Menu, id)
    if not m:
        return _error("NOT_FOUND", "ไม่พบเมนู", 404)
    if m.restaurant and _is_system_restaurant_name(m.restaurant.name):
        return _error("FORBIDDEN", "ไม่สามารถแก้ไขเมนูของระบบได้", 403)

    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    if 'name' in data or 'menu_name' in data:
        raw_name = data.get('name') if 'name' in data else data.get('menu_name')
        name, err = _parse_text(raw_name, "ชื่อเมนู", 100, required=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        dup = Menu.query.filter(
            Menu.restaurant_id == m.restaurant_id,
            func.lower(Menu.menu_name) == name.lower(),
            Menu.id != m.id,
        ).first()
        if dup:
            return _error("VALIDATION_ERROR", "มีเมนูชื่อนี้ในร้านนี้อยู่แล้ว", 400)
        m.menu_name = name

    if 'price' in data:
        price, err = _parse_money(data['price'], "ราคา", allow_zero=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        m.price = price

    try:
        db.session.commit()
        _invalidate_menu_cache()
        return jsonify({
            "success": True,
            "data": {
                "id": m.id,
                "restaurant_id": m.restaurant_id,
                "name": m.menu_name,
                "price": to_money_float(m.price),
                "is_active": True,
            }
        })
    except IntegrityError:
        db.session.rollback()
        return _error("VALIDATION_ERROR", "มีเมนูชื่อนี้ในร้านนี้อยู่แล้ว", 400)
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถแก้ไขเมนูได้", 500)


@api_bp.route('/menus/<int:id>', methods=['DELETE'])
@token_required
def delete_menu(current_user, id):
    m = db.session.get(Menu, id)
    if not m:
        return _error("NOT_FOUND", "ไม่พบเมนู", 404)
    if m.restaurant and _is_system_restaurant_name(m.restaurant.name):
        return _error("FORBIDDEN", "ไม่สามารถลบเมนูของระบบได้", 403)

    if Expense.query.filter_by(menu_id=m.id).first():
        return _error("CONFLICT", "ไม่สามารถลบเมนูนี้ได้ เนื่องจากมีประวัติรายจ่ายอ้างอิงอยู่", 409)

    try:
        db.session.delete(m)
        db.session.commit()
        _invalidate_menu_cache()
        return jsonify({"success": True, "message": "ลบเมนูสำเร็จ"})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถลบเมนูได้", 500)


# --- Expenses ---

@api_bp.route('/expenses', methods=['GET'])
@token_required
def get_expenses(current_user):
    page = max(1, request.args.get('page', 1, type=int) or 1)
    per_page = request.args.get('per_page', 10, type=int) or 10
    per_page = max(1, min(per_page, MAX_PER_PAGE))

    query = (
        Expense.query
        .options(joinedload(Expense.menu).joinedload(Menu.restaurant))
        .filter_by(user_id=current_user.id)
    )
    query, filter_err = _apply_expense_filters(query, request.args)
    if filter_err:
        return _error("VALIDATION_ERROR", filter_err, 400)

    query = query.order_by(Expense.expense_date.desc(), Expense.created_at.desc(), Expense.id.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "success": True,
        "data": [_serialize_expense(e) for e in pagination.items],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": pagination.total,
            "total_pages": pagination.pages
        }
    })


@api_bp.route('/expenses', methods=['POST'])
@token_required
def create_expense(current_user):
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    fields, err = _validate_expense_payload(data, partial=False)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    try:
        expense = Expense(user_id=current_user.id, **fields)
        db.session.add(expense)
        db.session.commit()
        return jsonify({"success": True, "data": {"id": expense.id}}), 201
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถบันทึกรายการได้", 500)


@api_bp.route('/expenses/<int:id>', methods=['GET'])
@token_required
def get_expense(current_user, id):
    e = (
        Expense.query
        .options(joinedload(Expense.menu).joinedload(Menu.restaurant))
        .filter_by(id=id, user_id=current_user.id)
        .first()
    )
    if not e:
        return _error("NOT_FOUND", "ไม่พบรายการ", 404)

    return jsonify({"success": True, "data": _serialize_expense(e)})


@api_bp.route('/expenses/<int:id>', methods=['PUT'])
@token_required
def update_expense(current_user, id):
    e = db.session.get(Expense, id)
    if not e or e.user_id != current_user.id:
        return _error("NOT_FOUND", "ไม่พบรายการ", 404)

    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    fields, err = _validate_expense_payload(data, partial=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    try:
        for key, value in fields.items():
            setattr(e, key, value)
        db.session.commit()
        return jsonify({"success": True, "data": {"id": e.id}})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถแก้ไขรายการได้", 500)


@api_bp.route('/expenses/<int:id>', methods=['DELETE'])
@token_required
def delete_expense(current_user, id):
    e = db.session.get(Expense, id)
    if not e or e.user_id != current_user.id:
        return _error("NOT_FOUND", "ไม่พบรายการ", 404)

    try:
        db.session.delete(e)
        db.session.commit()
        return jsonify({"success": True, "message": "ลบรายการสำเร็จ"})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถลบรายการได้", 500)


@api_bp.route('/expenses/export', methods=['GET'])
@token_required
def export_expenses(current_user):
    query = (
        Expense.query
        .options(joinedload(Expense.menu).joinedload(Menu.restaurant))
        .filter_by(user_id=current_user.id)
    )
    query, filter_err = _apply_expense_filters(query, request.args)
    if filter_err:
        return _error("VALIDATION_ERROR", filter_err, 400)

    expenses = query.order_by(Expense.expense_date.desc(), Expense.created_at.desc(), Expense.id.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['วันที่', 'หมวดหมู่', 'ร้านอาหาร', 'เมนู', 'ราคา', 'หมายเหตุ'])

    for e in expenses:
        restaurant_name = e.menu.restaurant.name if e.menu and e.menu.restaurant else ''
        menu_name = e.menu.menu_name if e.menu else ''
        category_label = CSV_CATEGORY_LABELS.get(normalize_category(e.category), 'อื่นๆ')
        writer.writerow([
            e.expense_date.strftime('%Y-%m-%d'),
            _sanitize_csv_cell(category_label),
            _sanitize_csv_cell(restaurant_name),
            _sanitize_csv_cell(menu_name),
            f"{to_decimal(e.price):.2f}",
            _sanitize_csv_cell(e.note),
        ])

    filename = f"expenses-{bangkok_today().isoformat()}.csv"
    return Response(
        output.getvalue().encode('utf-8-sig'),
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={filename}"}
    )


@api_bp.route('/expenses/batch', methods=['POST'])
@token_required
def create_expenses_batch(current_user):
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    expenses_data = data.get('expenses')
    if not isinstance(expenses_data, list) or not expenses_data:
        return _error("VALIDATION_ERROR", "ไม่พบข้อมูลรายจ่าย", 400)
    if len(expenses_data) > MAX_BATCH_SIZE:
        return _error("VALIDATION_ERROR", f"บันทึกได้สูงสุด {MAX_BATCH_SIZE} รายการต่อครั้ง", 400)

    created_ids = []
    try:
        for idx, edata in enumerate(expenses_data, start=1):
            if not isinstance(edata, dict):
                db.session.rollback()
                return _error("VALIDATION_ERROR", f"ข้อมูลรายการที่ {idx} ไม่ถูกต้อง", 400)
            fields, err = _validate_expense_payload(edata, partial=False)
            if err:
                db.session.rollback()
                return _error("VALIDATION_ERROR", f"รายการที่ {idx}: {err}", 400)
            expense = Expense(user_id=current_user.id, **fields)
            db.session.add(expense)
            db.session.flush()
            created_ids.append(expense.id)

        db.session.commit()
        return jsonify({"success": True, "data": {"ids": created_ids}}), 201
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถบันทึกรายจ่ายหลายรายการได้", 500)


# --- Daily Budget ---

@api_bp.route('/budget', methods=['GET'])
@token_required
def get_budget(current_user):
    today = bangkok_today()
    spent_today = to_decimal(
        db.session.query(db.func.sum(Expense.price)).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date == today
        ).scalar()
    )

    daily_budget = to_decimal(current_user.daily_budget)
    remaining_today = daily_budget - spent_today

    return jsonify({
        "success": True,
        "data": {
            "daily_budget": to_money_float(current_user.daily_budget),
            "spent_today": to_money_float(spent_today),
            "remaining_today": to_money_float(remaining_today),
            "is_over_budget": bool(
                current_user.daily_budget is not None
                and daily_budget > ZERO_MONEY
                and spent_today > daily_budget
            )
        }
    })


@api_bp.route('/budget', methods=['PUT'])
@token_required
def update_budget(current_user):
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    if 'daily_budget' not in data:
        return _error("VALIDATION_ERROR", "ข้อมูลไม่ถูกต้อง", 400)

    daily_budget, err = _parse_money(data['daily_budget'], "งบประมาณรายวัน", allow_zero=True, allow_none=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    try:
        current_user.daily_budget = daily_budget
        db.session.commit()
        return jsonify({"success": True, "message": "อัปเดตงบประมาณสำเร็จ"})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถอัปเดตงบประมาณได้", 500)


# --- Analytics ---

@api_bp.route('/analytics/summary', methods=['GET'])
@token_required
def get_analytics_summary(current_user):
    today = bangkok_today()
    this_month = today.replace(day=1)

    spent_today = to_decimal(
        db.session.query(db.func.sum(Expense.price)).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date == today
        ).scalar()
    )

    spent_month = to_decimal(
        db.session.query(db.func.sum(Expense.price)).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= this_month,
            Expense.expense_date <= today
        ).scalar()
    )

    expense_count = Expense.query.filter_by(user_id=current_user.id).count()

    return jsonify({
        "success": True,
        "data": {
            "spent_today": to_money_float(spent_today),
            "spent_month": to_money_float(spent_month),
            "total_expenses": expense_count
        }
    })


@api_bp.route('/analytics/trend', methods=['GET'])
@token_required
def get_analytics_trend(current_user):
    start_date, end_date, err = _resolve_analytics_range(request.args, default_days=7)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    expenses = db.session.query(
        Expense.expense_date,
        db.func.sum(Expense.price).label('total')
    ).filter(
        Expense.user_id == current_user.id,
        Expense.expense_date >= start_date,
        Expense.expense_date <= end_date,
    ).group_by(Expense.expense_date).all()

    expense_dict = {str(d): to_money_float(to_decimal(t)) for d, t in expenses}
    num_days = (end_date - start_date).days + 1
    dates = [(start_date + datetime.timedelta(days=i)).isoformat() for i in range(num_days)]
    data = [expense_dict.get(d, 0.0) for d in dates]

    return jsonify({
        "success": True,
        "data": {
            "dates": dates,
            "amounts": data
        }
    })


@api_bp.route('/analytics/categories', methods=['GET'])
@token_required
def get_analytics_categories(current_user):
    start_date, end_date, err = _resolve_analytics_range(request.args, default_month=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    rows = db.session.query(
        Expense.category,
        db.func.sum(Expense.price).label('total')
    ).filter(
        Expense.user_id == current_user.id,
        Expense.expense_date >= start_date,
        Expense.expense_date <= end_date,
    ).group_by(Expense.category).all()

    # Merge legacy Thai & canonical English categories into canonical buckets
    aggregated: dict[str, Decimal] = {}
    for cat, total in rows:
        key = normalize_category(cat)
        aggregated[key] = aggregated.get(key, ZERO_MONEY) + to_decimal(total)

    result = [
        {"category": k, "amount": to_money_float(v)}
        for k, v in sorted(aggregated.items(), key=lambda item: item[1], reverse=True)
    ]

    return jsonify({
        "success": True,
        "data": result
    })


@api_bp.route('/analytics/calendar', methods=['GET'])
@token_required
def get_analytics_calendar(current_user):
    start_date, end_date, err = _resolve_analytics_range(request.args, default_days=30)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    expenses = db.session.query(
        Expense.expense_date,
        db.func.sum(Expense.price).label('total')
    ).filter(
        Expense.user_id == current_user.id,
        Expense.expense_date >= start_date,
        Expense.expense_date <= end_date,
    ).group_by(Expense.expense_date).all()

    return jsonify({
        "success": True,
        "data": [{"date": str(d), "amount": to_money_float(to_decimal(t))} for d, t in expenses]
    })


@api_bp.route('/analytics/insights', methods=['GET'])
@token_required
def get_analytics_insights(current_user):
    today = bangkok_today()
    start_date, end_date, err = _resolve_analytics_range(request.args, default_month=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    top_menus_rows = (
        db.session.query(
            Menu.menu_name,
            Restaurant.name,
            db.func.count(Expense.id).label('count'),
            db.func.sum(Expense.price).label('total'),
        )
        .join(Menu, Expense.menu_id == Menu.id)
        .join(Restaurant, Menu.restaurant_id == Restaurant.id)
        .filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= end_date,
            ~Restaurant.name.in_(SYSTEM_RESTAURANT_NAMES),
        )
        .group_by(Menu.id, Menu.menu_name, Restaurant.name)
        .order_by(db.desc('count'), db.desc('total'))
        .limit(5)
        .all()
    )

    top_restaurants_rows = (
        db.session.query(
            Restaurant.id,
            Restaurant.name,
            db.func.count(Expense.id).label('count'),
            db.func.sum(Expense.price).label('total'),
        )
        .join(Menu, Expense.menu_id == Menu.id)
        .join(Restaurant, Menu.restaurant_id == Restaurant.id)
        .filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= end_date,
            ~Restaurant.name.in_(SYSTEM_RESTAURANT_NAMES),
        )
        .group_by(Restaurant.id, Restaurant.name)
        .order_by(db.desc('total'), db.desc('count'))
        .limit(5)
        .all()
    )

    if request.args.get('year') is not None and request.args.get('month') is not None:
        cur_month_start = start_date
        cur_month_end = min(end_date, today) if start_date <= today <= end_date else end_date
    else:
        cur_month_start = today.replace(day=1)
        cur_month_end = today
    prev_month_end = cur_month_start - datetime.timedelta(days=1)
    prev_month_start = prev_month_end.replace(day=1)

    current_month_total = to_decimal(
        db.session.query(db.func.sum(Expense.price)).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= cur_month_start,
            Expense.expense_date <= cur_month_end,
        ).scalar()
    )

    previous_month_total = to_decimal(
        db.session.query(db.func.sum(Expense.price)).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= prev_month_start,
            Expense.expense_date <= prev_month_end,
        ).scalar()
    )

    mom_change_percent = None
    if previous_month_total > ZERO_MONEY:
        mom_change_percent = round(
            float(((current_month_total - previous_month_total) / previous_month_total) * Decimal("100")),
            1,
        )

    return jsonify({
        "success": True,
        "data": {
            "top_menus": [
                {"name": name, "restaurant": r_name, "count": int(cnt), "total": to_money_float(to_decimal(tot))}
                for name, r_name, cnt, tot in top_menus_rows
            ],
            "top_restaurants": [
                {"id": rid, "name": r_name, "count": int(cnt), "total": to_money_float(to_decimal(tot))}
                for rid, r_name, cnt, tot in top_restaurants_rows
            ],
            "current_month_total": to_money_float(current_month_total),
            "previous_month_total": to_money_float(previous_month_total),
            "mom_change_percent": mom_change_percent,
        }
    })


# --- Online Orders (with Expense auto-sync) ---

@api_bp.route('/orders', methods=['GET'])
@token_required
def get_orders(current_user):
    orders = (
        OnlineOrder.query
        .filter_by(user_id=current_user.id)
        .order_by(OnlineOrder.order_date.desc(), OnlineOrder.id.desc())
        .all()
    )
    return jsonify({
        "success": True,
        "data": [{
            "id": o.id,
            "platform": o.platform,
            "store_name": o.store_name,
            "item_name": o.item_name,
            "price": to_money_float(o.price),
            "shipping_cost": to_money_float(o.shipping_cost),
            "status": o.status,
            "order_date": o.order_date.isoformat(),
            "date": o.order_date.isoformat(),
            "tracking_number": o.tracking_number,
            "note": o.note,
            "expense_id": o.expense_id,
        } for o in orders]
    })


@api_bp.route('/orders', methods=['POST'])
@token_required
def create_order(current_user):
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    platform, err = _parse_text(data.get('platform'), "แพลตฟอร์ม", 50, required=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)
    store_name, err = _parse_text(data.get('store_name'), "ชื่อร้าน", 100, required=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)
    item_name, err = _parse_text(data.get('item_name'), "ชื่อสินค้า", 100, required=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)
    tracking_number, err = _parse_text(data.get('tracking_number'), "เลขพัสดุ", 100, required=False)
    if err:
        return _error("VALIDATION_ERROR", err, 400)
    note, err = _parse_text(data.get('note'), "หมายเหตุ", 200, required=False)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    price, err = _parse_money(data.get('price'), "ราคา", allow_zero=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    shipping_cost, err = _parse_money(data.get('shipping_cost', 0), "ค่าส่ง", allow_zero=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    if to_decimal(price) + to_decimal(shipping_cost) > MAX_MONEY_VALUE:
        return _error("VALIDATION_ERROR", "ยอดรวมราคาสินค้าและค่าส่งต้องไม่เกิน 9,999,999,999.99 บาท", 400)

    status, err = _parse_order_status(data.get('status'), allow_empty=True)
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    if 'date' in data and 'order_date' in data:
        raw_date = data.get('date') if data.get('date') not in (None, '') else data.get('order_date')
        if raw_date is None:
            order_date = bangkok_today()
        else:
            order_date, err = _parse_date(raw_date, "วันที่สั่งซื้อ")
            if err:
                return _error("VALIDATION_ERROR", err, 400)
    elif 'date' in data:
        if data.get('date') is None:
            order_date = bangkok_today()
        else:
            order_date, err = _parse_date(data.get('date'), "วันที่สั่งซื้อ")
            if err:
                return _error("VALIDATION_ERROR", err, 400)
    elif 'order_date' in data:
        if data.get('order_date') is None:
            order_date = bangkok_today()
        else:
            order_date, err = _parse_date(data.get('order_date'), "วันที่สั่งซื้อ")
            if err:
                return _error("VALIDATION_ERROR", err, 400)
    else:
        order_date = bangkok_today()

    try:
        order = OnlineOrder(
            user_id=current_user.id,
            platform=platform,
            store_name=store_name,
            item_name=item_name,
            price=price,
            shipping_cost=shipping_cost,
            status=status,
            order_date=order_date,
            tracking_number=tracking_number,
            note=note
        )
        db.session.add(order)
        db.session.flush()
        _sync_order_expense(order)
        db.session.commit()
        return jsonify({"success": True, "data": {"id": order.id, "expense_id": order.expense_id}}), 201
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถบันทึกคำสั่งซื้อได้", 500)


@api_bp.route('/orders/<int:id>', methods=['PUT'])
@token_required
def update_order(current_user, id):
    o = db.session.get(OnlineOrder, id)
    if not o or o.user_id != current_user.id:
        return _error("NOT_FOUND", "ไม่พบรายการ", 404)

    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    if 'platform' in data:
        platform, err = _parse_text(data['platform'], "แพลตฟอร์ม", 50, required=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        o.platform = platform
    if 'store_name' in data:
        store_name, err = _parse_text(data['store_name'], "ชื่อร้าน", 100, required=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        o.store_name = store_name
    if 'item_name' in data:
        item_name, err = _parse_text(data['item_name'], "ชื่อสินค้า", 100, required=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        o.item_name = item_name
    new_price = o.price
    new_shipping_cost = o.shipping_cost
    if 'price' in data:
        price, err = _parse_money(data['price'], "ราคา", allow_zero=True)
        if err:
            db.session.rollback()
            return _error("VALIDATION_ERROR", err, 400)
        new_price = price
    if 'shipping_cost' in data:
        shipping_cost, err = _parse_money(data['shipping_cost'], "ค่าส่ง", allow_zero=True)
        if err:
            db.session.rollback()
            return _error("VALIDATION_ERROR", err, 400)
        new_shipping_cost = shipping_cost
    if to_decimal(new_price) + to_decimal(new_shipping_cost) > MAX_MONEY_VALUE:
        db.session.rollback()
        return _error("VALIDATION_ERROR", "ยอดรวมราคาสินค้าและค่าส่งต้องไม่เกิน 9,999,999,999.99 บาท", 400)
    o.price = new_price
    o.shipping_cost = new_shipping_cost
    if 'status' in data:
        status, err = _parse_order_status(data['status'], allow_empty=False)
        if err:
            db.session.rollback()
            return _error("VALIDATION_ERROR", err, 400)
        o.status = status
    if 'date' in data or 'order_date' in data:
        raw_date = (
            data.get('date')
            if ('date' in data and (data.get('date') not in (None, '') or 'order_date' not in data))
            else data.get('order_date')
        )
        order_date, err = _parse_date(raw_date, "วันที่สั่งซื้อ")
        if err:
            db.session.rollback()
            return _error("VALIDATION_ERROR", err, 400)
        o.order_date = order_date
    if 'tracking_number' in data:
        tracking_number, err = _parse_text(data['tracking_number'], "เลขพัสดุ", 100, required=False)
        if err:
            db.session.rollback()
            return _error("VALIDATION_ERROR", err, 400)
        o.tracking_number = tracking_number
    if 'note' in data:
        note, err = _parse_text(data['note'], "หมายเหตุ", 200, required=False)
        if err:
            db.session.rollback()
            return _error("VALIDATION_ERROR", err, 400)
        o.note = note

    try:
        _sync_order_expense(o)
        db.session.commit()
        return jsonify({"success": True, "data": {"id": o.id, "expense_id": o.expense_id}})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถแก้ไขคำสั่งซื้อได้", 500)


@api_bp.route('/orders/<int:id>', methods=['DELETE'])
@token_required
def delete_order(current_user, id):
    o = db.session.get(OnlineOrder, id)
    if not o or o.user_id != current_user.id:
        return _error("NOT_FOUND", "ไม่พบรายการ", 404)

    try:
        linked = db.session.get(Expense, o.expense_id) if o.expense_id else None
        o.expense_id = None
        if linked and linked.user_id == current_user.id:
            db.session.delete(linked)
        db.session.delete(o)
        db.session.commit()
        return jsonify({"success": True, "message": "ลบรายการสำเร็จ"})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถลบคำสั่งซื้อได้", 500)


# --- Monthly Budget ---

@api_bp.route('/monthly-budget', methods=['GET'])
@token_required
def get_monthly_budget(current_user):
    today = bangkok_today()
    year, month, err = _parse_year_month(
        request.args.get('year', today.year),
        request.args.get('month', today.month),
    )
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    mb = MonthlyBudget.query.filter_by(user_id=current_user.id, year=year, month=month).first()
    if not mb:
        return jsonify({"success": True, "data": None})

    return jsonify({
        "success": True,
        "data": {
            "id": mb.id,
            "year": mb.year,
            "month": mb.month,
            "monthly_income": to_money_float(mb.monthly_income),
            "fixed_internet": to_money_float(mb.fixed_internet),
            "fixed_phone": to_money_float(mb.fixed_phone),
            "fixed_water": to_money_float(mb.fixed_water),
            "fixed_electric": to_money_float(mb.fixed_electric),
            "fixed_rent": to_money_float(mb.fixed_rent),
            "fixed_other": to_money_float(mb.fixed_other),
            "fixed_other_note": mb.fixed_other_note,
            "total_fixed": to_money_float(mb.total_fixed),
            "remaining_for_variable": to_money_float(mb.remaining_for_variable),
        }
    })


@api_bp.route('/monthly-budget', methods=['PUT', 'POST'])
@token_required
def update_monthly_budget(current_user):
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    today = bangkok_today()
    year, month, err = _parse_year_month(
        data.get('year', today.year),
        data.get('month', today.month),
    )
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    numeric_fields = {
        'monthly_income': 'รายรับรายเดือน',
        'fixed_internet': 'ค่าอินเทอร์เน็ต',
        'fixed_phone': 'ค่าโทรศัพท์',
        'fixed_water': 'ค่าน้ำ',
        'fixed_electric': 'ค่าไฟ',
        'fixed_rent': 'ค่าเช่า',
        'fixed_other': 'ค่าใช้จ่ายคงที่อื่นๆ',
    }
    parsed_updates = {}
    for key, label in numeric_fields.items():
        if key in data:
            val, err = _parse_money(data[key], label, allow_zero=True)
            if err:
                return _error("VALIDATION_ERROR", err, 400)
            parsed_updates[key] = val

    fixed_other_note = None
    update_note = False
    if 'fixed_other_note' in data:
        fixed_other_note, err = _parse_text(data['fixed_other_note'], "หมายเหตุค่าใช้จ่ายอื่นๆ", 200, required=False)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        update_note = True

    mb = MonthlyBudget.query.filter_by(user_id=current_user.id, year=year, month=month).first()
    if not mb:
        mb = MonthlyBudget(user_id=current_user.id, year=year, month=month)
        db.session.add(mb)

    for key, val in parsed_updates.items():
        setattr(mb, key, val)
    if update_note:
        mb.fixed_other_note = fixed_other_note

    try:
        db.session.commit()
        return jsonify({"success": True, "data": {"id": mb.id}})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถบันทึกงบประมาณรายเดือนได้", 500)


@api_bp.route('/monthly-budget/summary', methods=['GET'])
@token_required
def get_monthly_budget_summary(current_user):
    today = bangkok_today()
    year, month, err = _parse_year_month(
        request.args.get('year', today.year),
        request.args.get('month', today.month),
    )
    if err:
        return _error("VALIDATION_ERROR", err, 400)

    mb = MonthlyBudget.query.filter_by(user_id=current_user.id, year=year, month=month).first()
    if not mb:
        return _error("NOT_FOUND", "ยังไม่ได้ตั้งค่างบประมาณเดือนนี้", 404)

    _, last_day = calendar.monthrange(year, month)
    start_date = datetime.date(year, month, 1)
    end_date = datetime.date(year, month, last_day)

    spent = to_decimal(
        db.session.query(db.func.sum(Expense.price)).filter(
            Expense.user_id == current_user.id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= end_date
        ).scalar()
    )

    net_after_fixed = to_decimal(mb.monthly_income) - mb.total_fixed
    remaining_balance = net_after_fixed - spent

    return jsonify({
        "success": True,
        "data": {
            "total_income": to_money_float(mb.monthly_income),
            "total_fixed": to_money_float(mb.total_fixed),
            "remaining_for_variable": to_money_float(mb.remaining_for_variable),
            "net_after_fixed": to_money_float(net_after_fixed),
            "total_spent_variable": to_money_float(spent),
            "remaining_balance": to_money_float(remaining_balance),
        }
    })


# --- Profile & Telegram One-Time Link Codes ---

@api_bp.route('/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    return jsonify({
        "success": True,
        "data": {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "daily_budget": to_money_float(current_user.daily_budget),
            "wishlist_name": current_user.wishlist_name,
            "wishlist_price": to_money_float(current_user.wishlist_price),
        }
    })


@api_bp.route('/profile', methods=['PUT'])
@token_required
def update_profile(current_user):
    data, err_resp = _get_json_body()
    if err_resp:
        return err_resp

    if 'email' in data:
        email, err = _parse_text(data['email'], "อีเมล", 120, required=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        email = email.lower()
        if not EMAIL_RE.match(email):
            return _error("VALIDATION_ERROR", "รูปแบบอีเมลไม่ถูกต้อง", 400)
        existing = User.query.filter(func.lower(User.email) == email, User.id != current_user.id).first()
        if existing:
            return _error("VALIDATION_ERROR", "อีเมลนี้มีในระบบแล้ว", 400)
        current_user.email = email

    if 'daily_budget' in data:
        daily_budget, err = _parse_money(data['daily_budget'], "งบประมาณรายวัน", allow_zero=True, allow_none=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        current_user.daily_budget = daily_budget

    if 'wishlist_name' in data:
        wishlist_name, err = _parse_text(data['wishlist_name'], "ชื่อเป้าหมาย", 100, required=False)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        current_user.wishlist_name = wishlist_name

    if 'wishlist_price' in data:
        wishlist_price, err = _parse_money(data['wishlist_price'], "ราคาเป้าหมาย", allow_zero=True, allow_none=True)
        if err:
            return _error("VALIDATION_ERROR", err, 400)
        current_user.wishlist_price = wishlist_price

    if 'password' in data and data['password']:
        if not isinstance(data['password'], str):
            return _error("VALIDATION_ERROR", "รหัสผ่านต้องเป็นข้อความ", 400)
        new_password = data['password']
        if len(new_password) < MIN_PASSWORD_LENGTH:
            return _error("VALIDATION_ERROR", f"รหัสผ่านต้องมีอย่างน้อย {MIN_PASSWORD_LENGTH} ตัวอักษร", 400)
        current_user.set_password(new_password)

    try:
        db.session.commit()
        return jsonify({"success": True, "message": "อัปเดตโปรไฟล์สำเร็จ"})
    except IntegrityError:
        db.session.rollback()
        return _error("VALIDATION_ERROR", "อีเมลนี้มีในระบบแล้ว", 400)
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถอัปเดตโปรไฟล์ได้", 500)


@api_bp.route('/profile/telegram-status', methods=['GET'])
@token_required
def get_telegram_status(current_user):
    link = TelegramLink.query.filter_by(user_id=current_user.id).first()
    return jsonify({
        "success": True,
        "data": {
            "linked": bool(link),
            "linked_at": link.linked_at.isoformat() if link else None,
        }
    })


@api_bp.route('/profile/telegram-code', methods=['POST'])
@token_required
def create_telegram_link_code(current_user):
    try:
        # Remove any old unused codes for this user so only the latest code is active
        TelegramLinkCode.query.filter_by(user_id=current_user.id, used_at=None).delete()

        alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
        code = ''.join(secrets.choice(alphabet) for _ in range(6))
        while TelegramLinkCode.query.filter_by(code=code).first():
            code = ''.join(secrets.choice(alphabet) for _ in range(6))

        expires_at = utc_now() + datetime.timedelta(minutes=10)
        entry = TelegramLinkCode(user_id=current_user.id, code=code, expires_at=expires_at)
        db.session.add(entry)
        db.session.commit()

        return jsonify({
            "success": True,
            "data": {
                "code": code,
                "expires_at": expires_at.isoformat(),
            }
        }), 201
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถสร้างรหัสเชื่อมต่อ Telegram ได้", 500)


@api_bp.route('/profile/telegram-link', methods=['DELETE'])
@token_required
def unlink_telegram(current_user):
    try:
        link = TelegramLink.query.filter_by(user_id=current_user.id).first()
        if link:
            db.session.delete(link)
            db.session.commit()
        return jsonify({"success": True, "message": "ยกเลิกการเชื่อมต่อ Telegram แล้ว"})
    except Exception:
        db.session.rollback()
        return _error("INTERNAL_ERROR", "ไม่สามารถยกเลิกการเชื่อมต่อ Telegram ได้", 500)

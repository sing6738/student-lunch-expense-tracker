import csv
import os
import io
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps, lru_cache
from flask import (
    Flask,
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
    send_from_directory,
)
from flask_cors import CORS
from flask_migrate import Migrate
from flask_wtf import CSRFProtect
from flask_wtf.csrf import CSRFError
from sqlalchemy import extract, func

from config import Config, resolve_database_uri, is_production_env
from forms import BudgetForm, ExpenseForm, LoginForm, RegisterForm, ProfileForm, OnlineOrderForm, MonthlyBudgetForm
from models import (
    EXPENSE_CATEGORIES,
    MAX_MONEY_VALUE,
    MONEY_QUANT,
    SYSTEM_RESTAURANT_NAMES,
    ZERO_MONEY,
    Expense,
    Menu,
    Restaurant,
    User,
    db,
    OnlineOrder,
    MonthlyBudget,
    bangkok_today,
    to_decimal,
    to_money_float,
)
from sqlalchemy.orm import joinedload, contains_eager


csrf = CSRFProtect()
migrate = Migrate()

CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
SYSTEM_RESTAURANT_NAMES_LOWER = {name.lower() for name in SYSTEM_RESTAURANT_NAMES}


def _sanitize_csv_cell(value):
    text = "" if value is None else str(value)
    if text and text[0] in CSV_FORMULA_PREFIXES:
        return "'" + text
    return text


def _is_system_restaurant_name(name):
    return (name or "").strip().lower() in SYSTEM_RESTAURANT_NAMES_LOWER


# Simple in-memory cache for menu/restaurant data (plain dicts, never detached ORM instances)
# Invalidate by calling _invalidate_menu_cache()
_menu_cache = {"payload": None, "restaurants": None}

MENU_SEED = {
    "ข้าวราดแกง": [
        ("ธรรมดา", 30),
        ("เพิ่มไข่", 35),
        ("พิเศษ", 40),
        ("พิเศษ + ไข่", 45),
    ],
    "ก๋วยเตี๋ยว": [
        ("ธรรมดา", 30),
        ("พิเศษ", 35),
        ("พิเศษมาก", 40),
    ],
    "เครื่องดื่ม": [
        ("น้ำเปล่า", 5),
        ("น้ำสิงค์", 7),
        ("ชาเย็น", 20),
        ("โกโก้", 25),
    ],
    "ของทอด": [
        ("ไก่ทอด", 25),
        ("ลูกชิ้นทอด", 20),
        ("เฟรนช์ฟรายส์", 30),
    ],
    "อื่นๆ": [
        ("ขนม", 10),
        ("ผลไม้", 10),
        ("กำหนดเอง", 0),
    ],
    "สั่งของออนไลน์": [
        ("สั่งของออนไลน์", 0),
    ],
}



def create_app():
    app = Flask(__name__, static_folder="static")
    app.config.from_object(Config)
    Config.warn_if_insecure_defaults()
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 31536000
    app.config["SQLALCHEMY_DATABASE_URI"] = resolve_database_uri()

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    
    # Initialize CORS for /api/* routes
    CORS(app, resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", [])}})

    with app.app_context():
        db.create_all()
        seed_restaurants_and_menus()

    register_template_filters(app)
    register_error_handlers(app)

    # Legacy routes available under /legacy/...
    def legacy_url_build_error_handler(error, endpoint, values):
        if not endpoint.startswith("legacy.") and f"legacy.{endpoint}" in app.view_functions:
            return url_for(f"legacy.{endpoint}", **values)
        return None
    app.url_build_error_handlers.append(legacy_url_build_error_handler)

    legacy_bp = Blueprint("legacy", __name__, url_prefix="/legacy")
    register_routes(legacy_bp)
    app.register_blueprint(legacy_bp)
    
    from api import api_bp
    csrf.exempt(api_bp)
    app.register_blueprint(api_bp)

    @app.after_request
    def set_security_headers(response):
        if request.path == '/sw.js':
            response.headers['Service-Worker-Allowed'] = '/'

        # บังคับใช้ HTTPS เป็นเวลา 1 ปี + รวม subdomains (เฉพาะใน production/ไม่ใช่ debug)
        if not app.debug:
            response.headers['Strict-Transport-Security'] = (
                'max-age=31536000; includeSubDomains'
            )

        # ป้องกัน XSS - แยก CSP ระหว่าง dev และ production
        if app.debug or not is_production_env():
            response.headers['Content-Security-Policy'] = (
                "default-src 'self' http://localhost:5173 http://127.0.0.1:5173 ws://localhost:5173 ws://127.0.0.1:5173; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net http://localhost:5173; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
                "font-src 'self' data: https://cdn.jsdelivr.net https://fonts.gstatic.com; "
                "img-src 'self' data:; "
                "connect-src 'self' https: http: ws: wss:"
            )
        else:
            response.headers['Content-Security-Policy'] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
                "font-src 'self' data: https://cdn.jsdelivr.net https://fonts.gstatic.com; "
                "img-src 'self' data: blob:; "
                "connect-src 'self' https:; "
                "base-uri 'self'; "
                "frame-ancestors 'self'"
            )

        # ป้องกัน Clickjacking
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'

        # ป้องกัน MIME sniffing
        response.headers['X-Content-Type-Options'] = 'nosniff'

        # ควบคุม referrer information
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # จำกัดการเข้าถึง browser features ที่ไม่จำเป็น
        response.headers['Permissions-Policy'] = (
            'camera=(), microphone=(), geolocation=(), '
            'payment=(), usb=(), magnetometer=()'
        )

        return response


    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_spa(path):
        if path.startswith('api/') or path.startswith('legacy'):
            abort(404)
        if path and os.path.exists(os.path.join(app.static_folder, path)):
            return send_from_directory(app.static_folder, path)
        return send_from_directory(app.static_folder, 'index.html')

    return app


def register_error_handlers(app):
    @app.errorhandler(404)
    def not_found_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": {"code": "NOT_FOUND", "message": "ไม่พบเส้นทาง API"}}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": {"code": "INTERNAL_ERROR", "message": "เกิดข้อผิดพลาดภายในเซิร์ฟเวอร์"}}), 500
        return render_template("errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": {"code": "CSRF_ERROR", "message": "คำขอไม่ถูกต้องหรือหมดอายุ"}}), 400
        flash("เซสชั่นหมดอายุ กรุณารีเฟรชหน้าแล้วลองใหม่อีกครั้ง", "danger")
        return redirect(request.url)


def seed_restaurants_and_menus():
    for restaurant_name, menus in MENU_SEED.items():
        restaurant = Restaurant.query.filter_by(name=restaurant_name).first()
        if restaurant is None:
            restaurant = Restaurant(name=restaurant_name)
            db.session.add(restaurant)
            db.session.flush()

        existing = {menu.menu_name for menu in restaurant.menus}
        for menu_name, price in menus:
            if menu_name not in existing:
                db.session.add(Menu(restaurant=restaurant, menu_name=menu_name, price=to_decimal(price)))
    db.session.commit()


def register_template_filters(app):
    @app.template_filter("baht")
    def baht(value):
        try:
            return f"{to_decimal(value):,.2f}"
        except (ValueError, TypeError):
            return "0.00"


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("กรุณาเข้าสู่ระบบก่อนใช้งาน", "warning")
            return redirect(url_for("login", next=request.path))
        if current_user() is None:
            session.clear()
            flash("Session หมดอายุ กรุณาเข้าสู่ระบบใหม่", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return db.session.get(User, user_id)


def _refresh_menu_cache():
    restaurants = (
        Restaurant.query
        .options(joinedload(Restaurant.menus))
        .filter(~Restaurant.name.in_(SYSTEM_RESTAURANT_NAMES))
        .order_by(Restaurant.name.asc())
        .all()
    )
    payload = {
        str(restaurant.id): [
            {"id": menu.id, "name": menu.menu_name, "price": to_money_float(menu.price)}
            for menu in sorted(restaurant.menus, key=lambda item: item.menu_name)
        ]
        for restaurant in restaurants
    }
    plain_restaurants = [{"id": r.id, "name": r.name} for r in restaurants]
    _menu_cache["payload"] = payload
    _menu_cache["restaurants"] = plain_restaurants
    return payload, plain_restaurants


def get_menu_payload():
    if _menu_cache["payload"] is not None:
        return _menu_cache["payload"]
    payload, _ = _refresh_menu_cache()
    return payload


def _get_cached_restaurants():
    """Get cached restaurants as plain dicts, or fetch and cache if empty."""
    if _menu_cache["restaurants"] is not None:
        return _menu_cache["restaurants"]
    _, plain_restaurants = _refresh_menu_cache()
    return plain_restaurants


def _invalidate_menu_cache():
    """Call this whenever restaurant/menu data is modified."""
    _menu_cache["payload"] = None
    _menu_cache["restaurants"] = None


def populate_expense_form_choices(form):
    restaurants = _get_cached_restaurants()
    form.restaurant_id.choices = [(r["id"], r["name"]) for r in restaurants]

    selected_restaurant_id = form.restaurant_id.data or (restaurants[0]["id"] if restaurants else 0)
    menus = Menu.query.filter_by(restaurant_id=selected_restaurant_id).order_by(Menu.menu_name.asc()).all()
    form.menu_id.choices = [(menu.id, menu.menu_name) for menu in menus]


def user_expenses_query(user_id):
    return (
        Expense.query.filter_by(user_id=user_id)
        .join(Menu)
        .join(Restaurant)
        .options(contains_eager(Expense.menu).contains_eager(Menu.restaurant))
    )


def period_total(user_id, start_date, end_date) -> Decimal:
    total = (
        db.session.query(func.coalesce(func.sum(Expense.price), 0))
        .filter(
            Expense.user_id == user_id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= end_date,
        )
        .scalar()
    )
    return to_decimal(total)


def dashboard_chart_data(user_id):
    today = bangkok_today()
    start = today - timedelta(days=6)
    rows = (
        db.session.query(Expense.expense_date, func.sum(Expense.price))
        .filter(Expense.user_id == user_id, Expense.expense_date >= start)
        .group_by(Expense.expense_date)
        .order_by(Expense.expense_date.asc())
        .all()
    )
    totals = {row[0]: to_money_float(to_decimal(row[1])) for row in rows}
    labels = []
    values = []
    for offset in range(7):
        day = start + timedelta(days=offset)
        labels.append(day.strftime("%d/%m"))
        values.append(totals.get(day, 0.0))
    return {"labels": labels, "values": values}


def analytics_payload(user_id):
    today = bangkok_today()
    monthly_rows = (
        db.session.query(
            extract("year", Expense.expense_date).label("year"),
            extract("month", Expense.expense_date).label("month"),
            func.sum(Expense.price),
        )
        .filter(Expense.user_id == user_id)
        .group_by("year", "month")
        .order_by("year", "month")
        .all()
    )

    restaurant_rows = (
        db.session.query(Restaurant.name, func.count(Expense.id), func.sum(Expense.price))
        .join(Menu, Menu.restaurant_id == Restaurant.id)
        .join(Expense, Expense.menu_id == Menu.id)
        .filter(Expense.user_id == user_id)
        .group_by(Restaurant.id)
        .order_by(func.count(Expense.id).desc())
        .all()
    )
    menu_rows = (
        db.session.query(Menu.menu_name, func.count(Expense.id))
        .join(Expense, Expense.menu_id == Menu.id)
        .filter(Expense.user_id == user_id)
        .group_by(Menu.id)
        .order_by(func.count(Expense.id).desc())
        .all()
    )

    day_count = (
        db.session.query(func.count(func.distinct(Expense.expense_date)))
        .filter(Expense.user_id == user_id)
        .scalar()
    )
    total_spent = to_decimal(
        db.session.query(func.coalesce(func.sum(Expense.price), 0))
        .filter(Expense.user_id == user_id)
        .scalar()
    )

    daily_rows = (
        db.session.query(Expense.expense_date, func.sum(Expense.price))
        .filter(Expense.user_id == user_id)
        .group_by(Expense.expense_date)
        .order_by(Expense.expense_date.desc())
        .limit(30)
        .all()
    )
    daily_rows.reverse()  # Show in chronological order (oldest to newest)

    monthly_labels = [f"{int(month):02d}/{int(year)}" for year, month, _ in monthly_rows]
    monthly_values = [to_money_float(to_decimal(total)) for _, _, total in monthly_rows]

    return {
        "favorite_restaurant": restaurant_rows[0][0] if restaurant_rows else "-",
        "favorite_menu": menu_rows[0][0] if menu_rows else "-",
        "average_per_day": to_money_float(total_spent / Decimal(day_count)) if day_count else 0.0,
        "monthly_total": to_money_float(period_total(user_id, today.replace(day=1), today)),
        "pie": {
            "labels": [row[0] for row in restaurant_rows],
            "values": [to_money_float(to_decimal(row[2])) for row in restaurant_rows],
        },
        "bar": {"labels": monthly_labels, "values": monthly_values},
        "line": {
            "labels": [row[0].strftime("%d/%m") for row in daily_rows],
            "values": [to_money_float(to_decimal(row[1])) for row in daily_rows],
        },
    }


def get_or_create_monthly_budget(user_id, year, month):
    """ดึงหรือสร้าง MonthlyBudget สำหรับเดือนที่กำหนด"""
    budget = MonthlyBudget.query.filter_by(
        user_id=user_id, year=year, month=month
    ).first()
    if budget is None:
        # ลองคัดลอกข้อมูลจากเดือนก่อน
        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        prev = MonthlyBudget.query.filter_by(
            user_id=user_id, year=prev_year, month=prev_month
        ).first()
        if prev:
            budget = MonthlyBudget(
                user_id=user_id,
                year=year,
                month=month,
                monthly_income=to_decimal(prev.monthly_income),
                fixed_internet=to_decimal(prev.fixed_internet),
                fixed_phone=to_decimal(prev.fixed_phone),
                fixed_water=to_decimal(prev.fixed_water),
                fixed_electric=to_decimal(prev.fixed_electric),
                fixed_rent=to_decimal(prev.fixed_rent),
                fixed_other=to_decimal(prev.fixed_other),
                fixed_other_note=prev.fixed_other_note,
            )
        else:
            budget = MonthlyBudget(user_id=user_id, year=year, month=month)
        
        try:
            db.session.add(budget)
            db.session.commit()
        except Exception:
            db.session.rollback()
            # ดึงข้อมูลอีกครั้งหากถูกสร้างโดย thread/process อื่นในระหว่างนี้
            budget = MonthlyBudget.query.filter_by(
                user_id=user_id, year=year, month=month
            ).first()
    return budget


def register_routes(app):
    @app.context_processor
    def inject_user():
        return {"current_user": current_user()}

    @app.route("/")
    def index():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
            
        form = RegisterForm()
        if form.validate_on_submit():
            username_exists = User.query.filter(func.lower(User.username) == form.username.data.strip().lower()).first()
            email_exists = User.query.filter(func.lower(User.email) == form.email.data.strip().lower()).first()
            if username_exists:
                flash("ชื่อผู้ใช้นี้ถูกใช้งานแล้ว", "danger")
            elif email_exists:
                flash("อีเมลนี้ถูกใช้งานแล้ว", "danger")
            else:
                user = User(
                    username=form.username.data.strip(),
                    email=form.email.data.strip().lower(),
                )
                user.set_password(form.password.data)
                db.session.add(user)
                db.session.commit()
                flash("สมัครสมาชิกสำเร็จ กรุณาเข้าสู่ระบบ", "success")
                return redirect(url_for("login"))
        return render_template("register.html", form=form)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
            
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter(func.lower(User.username) == form.username.data.strip().lower()).first()
            if user and user.check_password(form.password.data):
                session.clear()
                session["user_id"] = user.id
                session["username"] = user.username
                flash("เข้าสู่ระบบสำเร็จ", "success")
                return redirect(url_for("dashboard"))
            flash("ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง", "danger")
        return render_template("login.html", form=form)

    @app.route("/logout")
    def logout():
        session.clear()
        flash("ออกจากระบบแล้ว", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard", methods=["GET", "POST"])
    @login_required
    def dashboard():
        user = current_user()
        if request.method == "POST":
            if request.form.get("clear_wishlist"):
                user.wishlist_name = None
                user.wishlist_price = None
                db.session.commit()
                flash("ลบเป้าหมายของขวัญเรียบร้อยแล้ว", "success")
            else:
                wishlist_name = request.form.get("wishlist_name")
                wishlist_price = request.form.get("wishlist_price")
                daily_budget = request.form.get("daily_budget")
                try:
                    new_daily_budget = None
                    update_daily_budget = False
                    if daily_budget is not None and str(daily_budget).strip():
                        val = to_decimal(str(daily_budget).strip())
                        if val < ZERO_MONEY:
                            raise ValueError("งบประมาณต้องไม่ติดลบ")
                        if val > MAX_MONEY_VALUE:
                            raise ValueError("งบประมาณต้องไม่เกิน 9,999,999,999.99 บาท")
                        new_daily_budget = val
                        update_daily_budget = True

                    new_wishlist_name = None
                    new_wishlist_price = None
                    update_wishlist = False
                    if wishlist_name is not None and str(wishlist_name).strip():
                        cleaned_name = wishlist_name.strip()
                        if len(cleaned_name) > 100:
                            raise ValueError("ชื่อเป้าหมายต้องไม่เกิน 100 ตัวอักษร")
                        price_val = (
                            to_decimal(str(wishlist_price).strip())
                            if wishlist_price and str(wishlist_price).strip()
                            else ZERO_MONEY
                        )
                        if price_val < ZERO_MONEY:
                            raise ValueError("ราคาเป้าหมายต้องไม่ติดลบ")
                        if price_val > MAX_MONEY_VALUE:
                            raise ValueError("ราคาเป้าหมายต้องไม่เกิน 9,999,999,999.99 บาท")
                        new_wishlist_name = cleaned_name
                        new_wishlist_price = price_val
                        update_wishlist = True

                    if update_daily_budget:
                        user.daily_budget = new_daily_budget
                    if update_wishlist:
                        user.wishlist_name = new_wishlist_name
                        user.wishlist_price = new_wishlist_price
                    db.session.commit()
                    flash("ตั้งเป้าหมายและงบรายวันเรียบร้อยแล้ว", "success")
                except ValueError as e:
                    db.session.rollback()
                    msg = str(e) if ("ไม่ติดลบ" in str(e) or "ไม่เกิน" in str(e)) else "ราคาหรืองบไม่ถูกต้อง"
                    flash(msg, "danger")
            return redirect(url_for("dashboard"))

        today = bangkok_today()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)
        
        import calendar as cal_module
        last_day = cal_module.monthrange(today.year, today.month)[1]
        month_end = today.replace(day=last_day)

        today_total = period_total(user.id, today, today)
        week_total = period_total(user.id, week_start, today)
        month_total = period_total(user.id, month_start, month_end)
        latest_expenses = (
            Expense.query.filter_by(user_id=user.id)
            .options(joinedload(Expense.menu).joinedload(Menu.restaurant))
            .order_by(Expense.expense_date.desc(), Expense.created_at.desc(), Expense.id.desc())
            .limit(10)
            .all()
        )

        # คำนวณจากจำนวนวันที่มีรายการ (วันเรียน) ในเดือนนี้ทั้งหมด
        month_expenses = Expense.query.filter(
            Expense.user_id == user.id,
            Expense.expense_date >= month_start,
            Expense.expense_date <= month_end
        ).all()

        days_attended_set = set(exp.expense_date for exp in month_expenses if exp.expense_date <= today)
        days_attended = len(days_attended_set)

        # Monthly Budget ของเดือนนี้
        mb = get_or_create_monthly_budget(user.id, today.year, today.month)
        mb_income = to_decimal(mb.monthly_income)
        mb_setup_needed = mb_income == ZERO_MONEY  # แจ้งเตือนหากยังไม่ได้ตั้งงบ

        if not mb_setup_needed:
            daily_income = (mb_income / Decimal(last_day)).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
            total_income = daily_income * Decimal(days_attended)
            bills_goal = mb.total_fixed
        else:
            daily_income = Decimal("100.00")
            total_income = daily_income * Decimal(days_attended)
            bills_goal = Decimal("650.00")

        total_savings = total_income - month_total
        bills_saved = min(total_savings, bills_goal) if total_savings > ZERO_MONEY else ZERO_MONEY
        bills_progress = (
            min(round(float((bills_saved / bills_goal) * Decimal("100")), 1), 100.0)
            if bills_goal > ZERO_MONEY
            else 0
        )
        
        # เป้าหมายหักจากเงินออมรายวัน (Daily Savings)
        user_daily_budget = daily_income
        daily_savings = (Decimal(days_attended) * user_daily_budget) - month_total
        personal_savings = max(ZERO_MONEY, daily_savings)

        # หมวดหมู่
        category_totals_dec = {}
        calendar_data_dec = {}
        for exp in month_expenses:
            exp_price = to_decimal(exp.price)
            category_totals_dec[exp.category] = category_totals_dec.get(exp.category, ZERO_MONEY) + exp_price
            d_str = exp.expense_date.strftime("%Y-%m-%d")
            calendar_data_dec[d_str] = calendar_data_dec.get(d_str, ZERO_MONEY) + exp_price

        # dashboard.html computes `amount / (month_total|float) * 100`, so pass float values
        category_totals = {k: to_money_float(v) for k, v in category_totals_dec.items()}
        calendar_data = {k: to_money_float(v) for k, v in calendar_data_dec.items()}

        cal_month = cal_module.monthcalendar(today.year, today.month)

        # คำนวณ % เทียบกับงบรายเดือน
        mb_spend_pct = 0
        mb_variable_budget = mb.remaining_for_variable
        if mb_variable_budget > ZERO_MONEY:
            mb_spend_pct = min(round(float((month_total / mb_variable_budget) * Decimal("100")), 1), 999.0)

        # dashboard.html computes `monthly_budget.remaining_for_variable - month_total|float`
        mb_view = {
            "monthly_income": to_money_float(mb.monthly_income),
            "total_fixed": to_money_float(mb.total_fixed),
            "remaining_for_variable": to_money_float(mb.remaining_for_variable),
        }

        return render_template(
            "dashboard.html",
            today_total=today_total,
            week_total=week_total,
            month_total=to_money_float(month_total),
            latest_expenses=latest_expenses,
            chart_data=dashboard_chart_data(user.id),
            days_attended=days_attended,
            daily_income=daily_income,
            total_income=total_income,
            total_savings=total_savings,
            bills_goal=bills_goal,
            bills_saved=bills_saved,
            bills_progress=bills_progress,
            personal_savings=personal_savings,
            category_totals=category_totals,
            calendar_data=calendar_data,
            cal_month=cal_month,
            today=today,
            monthly_budget=mb_view,
            mb_setup_needed=mb_setup_needed,
            mb_spend_pct=mb_spend_pct,
        )

    @app.route("/expenses/add", methods=["GET", "POST"])
    @login_required
    def add_expense():
        form = ExpenseForm()
        if request.method == "POST":
            try:
                form.restaurant_id.data = int(request.form.get("restaurant_id", 0))
            except (ValueError, TypeError):
                form.restaurant_id.data = 0
        populate_expense_form_choices(form)
        if form.validate_on_submit():
            menu = db.session.get(Menu, form.menu_id.data)
            if menu is None or menu.restaurant_id != form.restaurant_id.data:
                flash("ข้อมูลเมนูไม่ถูกต้อง", "danger")
            else:
                expense = Expense(
                    user_id=session["user_id"],
                    menu_id=menu.id,
                    price=to_decimal(form.price.data),
                    category=form.category.data,
                    note=form.note.data.strip() if form.note.data else None,
                    expense_date=form.expense_date.data,
                )
                db.session.add(expense)
                db.session.commit()
                # รองรับ AJAX
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return jsonify({"ok": True, "message": "บันทึกรายการอาหารแล้ว"})
                flash("บันทึกรายการอาหารแล้ว", "success")
                return redirect(url_for("dashboard"))
        else:
            if request.method == "POST" and (request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json):
                return jsonify({"ok": False, "errors": form.errors}), 400
        return render_template("add_expense.html", form=form, menus_by_restaurant=get_menu_payload())

    @app.route("/expenses/add-multi", methods=["GET", "POST"])
    @login_required
    def add_multi_expenses():
        if request.method == "POST":
            if not request.is_json:
                return jsonify({"ok": False, "message": "Expected JSON data"}), 400
            
            data = request.get_json()
            expenses_data = data.get("expenses", [])
            if not expenses_data:
                return jsonify({"ok": False, "message": "ไม่พบข้อมูลรายการ"}), 400
                
            expenses_to_add = []
            for item in expenses_data:
                try:
                    restaurant_id = int(item.get("restaurant_id"))
                    menu_id = int(item.get("menu_id"))
                    raw_price = item.get("price", 0)
                    if raw_price is None or (isinstance(raw_price, str) and not raw_price.strip()):
                        raise ValueError("missing price")
                    price = to_decimal(raw_price)
                except (TypeError, ValueError):
                    db.session.rollback()
                    return jsonify({"ok": False, "message": "ข้อมูลไม่ถูกต้องทั้งหมด"}), 400

                if price < ZERO_MONEY:
                    db.session.rollback()
                    return jsonify({"ok": False, "message": "ราคาต้องไม่ติดลบ"}), 400
                if price > MAX_MONEY_VALUE:
                    db.session.rollback()
                    return jsonify({"ok": False, "message": "ราคาต้องไม่เกิน 9,999,999,999.99 บาท"}), 400

                menu = db.session.get(Menu, menu_id)
                if menu is None or menu.restaurant_id != restaurant_id:
                    db.session.rollback()
                    return jsonify({"ok": False, "message": "ข้อมูลเมนูไม่ถูกต้อง"}), 400

                exp_date_str = item.get("expense_date")
                try:
                    exp_date = datetime.strptime(exp_date_str, "%Y-%m-%d").date() if exp_date_str else bangkok_today()
                except ValueError:
                    db.session.rollback()
                    return jsonify({"ok": False, "message": "รูปแบบวันที่ไม่ถูกต้อง"}), 400

                category = item.get("category", "อื่นๆ")
                if category not in EXPENSE_CATEGORIES:
                    db.session.rollback()
                    return jsonify({"ok": False, "message": "หมวดหมู่ไม่ถูกต้อง"}), 400

                expenses_to_add.append(
                    Expense(
                        user_id=session["user_id"],
                        menu_id=menu.id,
                        price=price,
                        category=category,
                        note=(item.get("note") or "").strip()[:200] or None,
                        expense_date=exp_date,
                    )
                )

            for expense in expenses_to_add:
                db.session.add(expense)
            db.session.commit()
            flash(f"บันทึก {len(expenses_to_add)} รายการเรียบร้อยแล้ว", "success")
            return jsonify({"ok": True, "redirect": url_for("dashboard")})
                
        restaurants = (
            Restaurant.query
            .filter(~Restaurant.name.in_(SYSTEM_RESTAURANT_NAMES))
            .order_by(Restaurant.name.asc())
            .all()
        )
        return render_template("add_multi_expenses.html", menus_by_restaurant=get_menu_payload(), categories=EXPENSE_CATEGORIES, restaurants=restaurants)

    @app.route("/expenses/<int:expense_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_expense(expense_id):
        expense = Expense.query.filter_by(id=expense_id, user_id=session["user_id"]).first_or_404()
        if expense.online_order:
            flash("รายการนี้เป็นรายการสั่งของออนไลน์ กรุณาแก้ไขผ่านหน้าสั่งของออนไลน์", "info")
            return redirect(url_for("edit_online_order", order_id=expense.online_order.id))
        form = ExpenseForm(obj=expense)
        if request.method == "GET":
            form.restaurant_id.data = expense.menu.restaurant_id
            form.menu_id.data = expense.menu_id
        elif request.method == "POST":
            try:
                form.restaurant_id.data = int(request.form.get("restaurant_id", 0))
            except (ValueError, TypeError):
                form.restaurant_id.data = 0
        populate_expense_form_choices(form)
        if form.validate_on_submit():
            menu = db.session.get(Menu, form.menu_id.data)
            if menu is None or menu.restaurant_id != form.restaurant_id.data:
                flash("ข้อมูลเมนูไม่ถูกต้อง", "danger")
            else:
                expense.menu_id = menu.id
                expense.price = to_decimal(form.price.data)
                expense.category = form.category.data
                expense.note = form.note.data.strip() if form.note.data else None
                expense.expense_date = form.expense_date.data
                db.session.commit()
                flash("แก้ไขรายการแล้ว", "success")
                return redirect(url_for("history"))
        return render_template("add_expense.html", form=form, menus_by_restaurant=get_menu_payload(), expense=expense)

    @app.route("/expenses/<int:expense_id>/delete", methods=["POST"])
    @login_required
    def delete_expense(expense_id):
        expense = Expense.query.filter_by(id=expense_id, user_id=session["user_id"]).first_or_404()
        if expense.online_order:
            db.session.delete(expense.online_order)
        db.session.delete(expense)
        db.session.commit()
        flash("ลบรายการแล้ว", "info")
        return redirect(url_for("history"))

    @app.route("/history")
    @login_required
    def history():
        page = request.args.get("page", 1, type=int)
        if page < 1:
            page = 1
        search_date = request.args.get("date", "", type=str)
        restaurant_id = request.args.get("restaurant_id", 0, type=int)
        category = request.args.get("category", "", type=str)

        query = user_expenses_query(session["user_id"])
        if search_date:
            try:
                parsed_date = datetime.strptime(search_date, "%Y-%m-%d").date()
                query = query.filter(Expense.expense_date == parsed_date)
            except ValueError:
                flash("รูปแบบวันที่ไม่ถูกต้อง", "warning")
        if restaurant_id:
            query = query.filter(Restaurant.id == restaurant_id)
        if category and category in EXPENSE_CATEGORIES:
            query = query.filter(Expense.category == category)

        pagination = query.order_by(Expense.expense_date.desc(), Expense.created_at.desc(), Expense.id.desc()).paginate(
            page=page,
            per_page=current_app.config["ITEMS_PER_PAGE"],
            error_out=False,
        )
        restaurants = (
            Restaurant.query
            .filter(~Restaurant.name.in_(SYSTEM_RESTAURANT_NAMES))
            .order_by(Restaurant.name.asc())
            .all()
        )
        return render_template(
            "history.html",
            pagination=pagination,
            restaurants=restaurants,
            search_date=search_date,
            restaurant_id=restaurant_id,
            category=category,
            categories=EXPENSE_CATEGORIES,
        )

    @app.route("/history/export")
    @login_required
    def export_history():
        search_date = request.args.get("date", "", type=str)
        restaurant_id = request.args.get("restaurant_id", 0, type=int)
        category = request.args.get("category", "", type=str)

        query = user_expenses_query(session["user_id"])
        if search_date:
            try:
                parsed_date = datetime.strptime(search_date, "%Y-%m-%d").date()
                query = query.filter(Expense.expense_date == parsed_date)
            except ValueError:
                pass
        if restaurant_id:
            query = query.filter(Restaurant.id == restaurant_id)
        if category and category in EXPENSE_CATEGORIES:
            query = query.filter(Expense.category == category)

        expenses = query.order_by(Expense.expense_date.desc(), Expense.created_at.desc(), Expense.id.desc()).all()

        output = io.StringIO()
        output.write("\ufeff")  # BOM for Excel
        writer = csv.writer(output)
        writer.writerow(["วันที่", "ร้าน", "เมนู", "หมวดหมู่", "ราคา"])
        for exp in expenses:
            writer.writerow([
                exp.expense_date.strftime("%d/%m/%Y"),
                _sanitize_csv_cell(exp.menu.restaurant.name),
                _sanitize_csv_cell(exp.menu.menu_name),
                _sanitize_csv_cell(exp.category),
                f"{to_decimal(exp.price):.2f}",
            ])

        filename = f"expenses_{bangkok_today().strftime('%Y-%m-%d')}.csv"
        return Response(
            output.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    @app.route("/analytics")
    @login_required
    def analytics():
        data = analytics_payload(session["user_id"])
        return render_template("analytics.html", data=data)

    @app.route("/budget", methods=["GET", "POST"])
    @login_required
    def budget():
        user = current_user()
        form = BudgetForm(obj=user)
        if form.validate_on_submit():
            user.daily_budget = (
                to_decimal(form.daily_budget.data)
                if form.daily_budget.data is not None
                else None
            )
            db.session.commit()
            flash("บันทึกงบประมาณแล้ว", "success")
            return redirect(url_for("dashboard"))
        return render_template("budget.html", form=form)

    # =========================================================
    # Monthly Budget Routes — ระบบงบประมาณรายเดือน
    # =========================================================

    @app.route("/monthly-budget", methods=["GET", "POST"])
    @login_required
    def monthly_budget():
        """หน้าตั้งค่างบประมาณรายเดือน"""
        user = current_user()
        today = bangkok_today()

        # รองรับการดู/แก้ไขเดือนอื่น
        year = request.args.get("year", today.year, type=int)
        month = request.args.get("month", today.month, type=int)
        if year is None or month is None or not (1900 <= year <= 2100) or not (1 <= month <= 12):
            flash("ปีหรือเดือนไม่ถูกต้อง แสดงข้อมูลเดือนปัจจุบันแทน", "warning")
            year, month = today.year, today.month

        mb = get_or_create_monthly_budget(user.id, year, month)
        form = MonthlyBudgetForm(obj=mb)

        if form.validate_on_submit():
            mb.monthly_income = to_decimal(form.monthly_income.data)
            mb.fixed_internet = to_decimal(form.fixed_internet.data)
            mb.fixed_phone = to_decimal(form.fixed_phone.data)
            mb.fixed_water = to_decimal(form.fixed_water.data)
            mb.fixed_electric = to_decimal(form.fixed_electric.data)
            mb.fixed_rent = to_decimal(form.fixed_rent.data)
            mb.fixed_other = to_decimal(form.fixed_other.data)
            mb.fixed_other_note = form.fixed_other_note.data or None
            db.session.commit()
            flash(f"บันทึกงบประมาณเดือน {month:02d}/{year} เรียบร้อยแล้ว", "success")
            return redirect(url_for("monthly_budget", year=year, month=month))

        # ยอดรายจ่ายจริงของเดือนนี้
        month_start = date(year, month, 1)
        import calendar as cal_module
        last_day = cal_module.monthrange(year, month)[1]
        month_end = date(year, month, last_day)

        actual_spend = period_total(user.id, month_start, month_end)

        # รายละเอียดหมวดหมู่
        month_expenses = Expense.query.filter(
            Expense.user_id == user.id,
            Expense.expense_date >= month_start,
            Expense.expense_date <= month_end,
        ).all()
        category_totals = {}
        for exp in month_expenses:
            category_totals[exp.category] = category_totals.get(exp.category, ZERO_MONEY) + to_decimal(exp.price)

        # navigate months
        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        next_month = month + 1 if month < 12 else 1
        next_year = year if month < 12 else year + 1

        THAI_MONTHS = [
            "", "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน",
            "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม",
            "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"
        ]

        return render_template(
            "monthly_budget.html",
            form=form,
            mb=mb,
            year=year,
            month=month,
            month_name=THAI_MONTHS[month],
            actual_spend=actual_spend,
            category_totals=category_totals,
            prev_month=prev_month,
            prev_year=prev_year,
            next_month=next_month,
            next_year=next_year,
            today=today,
        )

    @app.route("/monthly-budget/summary")
    @login_required
    def monthly_budget_summary():
        """หน้าสรุปงบประมาณทุกเดือน"""
        user = current_user()
        today = bangkok_today()

        # ดึงงบประมาณทุกเดือนที่มีข้อมูล (12 เดือนล่าสุด)
        budgets = (
            MonthlyBudget.query.filter_by(user_id=user.id)
            .order_by(MonthlyBudget.year.desc(), MonthlyBudget.month.desc())
            .limit(12)
            .all()
        )

        summary_data = []
        for mb in budgets:
            import calendar as cal_module
            last_day = cal_module.monthrange(mb.year, mb.month)[1]
            month_start = date(mb.year, mb.month, 1)
            month_end = date(mb.year, mb.month, last_day)
            actual = period_total(user.id, month_start, month_end)
            net = to_decimal(mb.monthly_income) - mb.total_fixed - actual
            summary_data.append({
                "year": mb.year,
                "month": mb.month,
                "income": to_money_float(mb.monthly_income),
                "fixed": to_money_float(mb.total_fixed),
                "variable_budget": to_money_float(mb.remaining_for_variable),
                "actual_spend": to_money_float(actual),
                "net": to_money_float(net),
                "mb": mb,
            })

        return render_template(
            "monthly_budget_summary.html",
            summary_data=summary_data,
            today=today,
        )

    @app.route("/api/monthly-budget/setup-check")
    @login_required
    def api_monthly_budget_check():
        """API ตรวจสอบว่าเดือนนี้ได้ตั้งงบแล้วหรือยัง"""
        today = bangkok_today()
        mb = MonthlyBudget.query.filter_by(
            user_id=session["user_id"],
            year=today.year,
            month=today.month,
        ).first()
        if mb is None or to_decimal(mb.monthly_income) == ZERO_MONEY:
            return jsonify({"setup_needed": True})
        return jsonify({"setup_needed": False, "income": to_money_float(mb.monthly_income)})

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user = current_user()
        form = ProfileForm(obj=user)
        if form.validate_on_submit():
            if not user.check_password(form.old_password.data):
                flash("รหัสผ่านปัจจุบันไม่ถูกต้อง", "danger")
            else:
                email_changed = form.email.data.strip().lower() != user.email.lower()
                if email_changed:
                    email_exists = User.query.filter(User.email == form.email.data.strip().lower(), User.id != user.id).first()
                    if email_exists:
                        flash("อีเมลนี้ถูกใช้งานแล้วโดยผู้ใช้อื่น", "danger")
                        return render_template("profile.html", form=form)
                    user.email = form.email.data.strip().lower()

                if form.new_password.data:
                    user.set_password(form.new_password.data)

                db.session.commit()
                flash("แก้ไขข้อมูลส่วนตัวสำเร็จ", "success")
                return redirect(url_for("profile"))

        total_expenses = Expense.query.filter_by(user_id=user.id).count()
        total_spent = to_decimal(
            db.session.query(func.coalesce(func.sum(Expense.price), 0))
            .filter(Expense.user_id == user.id)
            .scalar()
        )

        return render_template("profile.html", form=form, total_expenses=total_expenses, total_spent=total_spent, today=bangkok_today())

    @app.route("/online-orders")
    @login_required
    def online_orders():
        page = request.args.get("page", 1, type=int)
        if page < 1:
            page = 1
        search_date = request.args.get("date", "", type=str)
        platform = request.args.get("platform", "", type=str)
        status = request.args.get("status", "", type=str)

        query = OnlineOrder.query.filter_by(user_id=session["user_id"])
        if search_date:
            try:
                parsed_date = datetime.strptime(search_date, "%Y-%m-%d").date()
                query = query.filter(OnlineOrder.order_date == parsed_date)
            except ValueError:
                flash("รูปแบบวันที่ไม่ถูกต้อง", "warning")
        if platform:
            query = query.filter(OnlineOrder.platform == platform)
        if status:
            query = query.filter(OnlineOrder.status == status)

        pagination = query.order_by(OnlineOrder.order_date.desc(), OnlineOrder.created_at.desc(), OnlineOrder.id.desc()).paginate(
            page=page,
            per_page=current_app.config["ITEMS_PER_PAGE"],
            error_out=False,
        )

        platforms = ["Shopee", "Lazada", "TikTok Shop", "Grab", "Lineman", "Foodpanda", "TikTok", "Facebook", "Instagram", "อื่นๆ"]
        statuses = ["สั่งซื้อแล้ว", "กำลังจัดส่ง", "ได้รับแล้ว", "ยกเลิก"]

        return render_template(
            "online_orders.html",
            pagination=pagination,
            search_date=search_date,
            platform=platform,
            status=status,
            platforms=platforms,
            statuses=statuses,
        )

    @app.route("/online-orders/add", methods=["GET", "POST"])
    @login_required
    def add_online_order():
        form = OnlineOrderForm()
        if form.validate_on_submit():
            order_price = to_decimal(form.price.data)
            order_shipping = to_decimal(form.shipping_cost.data)
            if order_price + order_shipping > MAX_MONEY_VALUE:
                flash("ยอดรวมราคาสินค้าและค่าส่งต้องไม่เกิน 9,999,999,999.99 บาท", "danger")
                return render_template("add_online_order.html", form=form)

            order = OnlineOrder(
                user_id=session["user_id"],
                platform=form.platform.data,
                store_name=form.store_name.data.strip(),
                item_name=form.item_name.data.strip(),
                price=order_price,
                shipping_cost=order_shipping,
                status=form.status.data,
                order_date=form.order_date.data,
                tracking_number=form.tracking_number.data.strip() if form.tracking_number.data else None,
                note=form.note.data.strip() if form.note.data else None,
            )
            db.session.add(order)
            db.session.flush()

            if order.status != "ยกเลิก":
                restaurant = Restaurant.query.filter_by(name="สั่งของออนไลน์").first()
                if not restaurant:
                    restaurant = Restaurant(name="สั่งของออนไลน์")
                    db.session.add(restaurant)
                    db.session.flush()
                menu = Menu.query.filter_by(restaurant_id=restaurant.id, menu_name="สั่งของออนไลน์").first()
                if not menu:
                    menu = Menu(restaurant=restaurant, menu_name="สั่งของออนไลน์", price=ZERO_MONEY)
                    db.session.add(menu)
                    db.session.flush()

                total_price = to_decimal(order.price) + to_decimal(order.shipping_cost)
                note_parts = [f"[{order.platform}] ร้าน: {order.store_name}", f"สินค้า: {order.item_name}"]
                if order.tracking_number:
                    note_parts.append(f"เลขพัสดุ: {order.tracking_number}")
                if order.note:
                    note_parts.append(f"หมายเหตุ: {order.note}")

                expense = Expense(
                    user_id=session["user_id"],
                    menu_id=menu.id,
                    price=total_price,
                    category="สั่งของออนไลน์",
                    note=" | ".join(note_parts)[:200],
                    expense_date=order.order_date,
                )
                db.session.add(expense)
                db.session.flush()
                order.expense_id = expense.id

            db.session.commit()
            flash("บันทึกรายการสั่งของออนไลน์และบันทึกรายจ่ายสำเร็จ", "success")
            return redirect(url_for("online_orders"))
        return render_template("add_online_order.html", form=form)

    @app.route("/online-orders/<int:order_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_online_order(order_id):
        order = OnlineOrder.query.filter_by(id=order_id, user_id=session["user_id"]).first_or_404()
        form = OnlineOrderForm(obj=order)
        if form.validate_on_submit():
            order_price = to_decimal(form.price.data)
            order_shipping = to_decimal(form.shipping_cost.data)
            if order_price + order_shipping > MAX_MONEY_VALUE:
                flash("ยอดรวมราคาสินค้าและค่าส่งต้องไม่เกิน 9,999,999,999.99 บาท", "danger")
                return render_template("add_online_order.html", form=form, order=order)

            order.platform = form.platform.data
            order.store_name = form.store_name.data.strip()
            order.item_name = form.item_name.data.strip()
            order.price = order_price
            order.shipping_cost = order_shipping
            order.status = form.status.data
            order.order_date = form.order_date.data
            order.tracking_number = form.tracking_number.data.strip() if form.tracking_number.data else None
            order.note = form.note.data.strip() if form.note.data else None

            if order.status == "ยกเลิก":
                if order.expense_id:
                    expense = db.session.get(Expense, order.expense_id)
                    if expense:
                        db.session.delete(expense)
                    order.expense_id = None
            else:
                restaurant = Restaurant.query.filter_by(name="สั่งของออนไลน์").first()
                if not restaurant:
                    restaurant = Restaurant(name="สั่งของออนไลน์")
                    db.session.add(restaurant)
                    db.session.flush()
                menu = Menu.query.filter_by(restaurant_id=restaurant.id, menu_name="สั่งของออนไลน์").first()
                if not menu:
                    menu = Menu(restaurant=restaurant, menu_name="สั่งของออนไลน์", price=ZERO_MONEY)
                    db.session.add(menu)
                    db.session.flush()

                total_price = to_decimal(order.price) + to_decimal(order.shipping_cost)
                note_parts = [f"[{order.platform}] ร้าน: {order.store_name}", f"สินค้า: {order.item_name}"]
                if order.tracking_number:
                    note_parts.append(f"เลขพัสดุ: {order.tracking_number}")
                if order.note:
                    note_parts.append(f"หมายเหตุ: {order.note}")

                if order.expense_id:
                    expense = db.session.get(Expense, order.expense_id)
                    if expense:
                        expense.price = total_price
                        expense.note = " | ".join(note_parts)[:200]
                        expense.expense_date = order.order_date
                    else:
                        expense = Expense(
                            user_id=session["user_id"],
                            menu_id=menu.id,
                            price=total_price,
                            category="สั่งของออนไลน์",
                            note=" | ".join(note_parts)[:200],
                            expense_date=order.order_date,
                        )
                        db.session.add(expense)
                        db.session.flush()
                        order.expense_id = expense.id
                else:
                    expense = Expense(
                        user_id=session["user_id"],
                        menu_id=menu.id,
                        price=total_price,
                        category="สั่งของออนไลน์",
                        note=" | ".join(note_parts)[:200],
                        expense_date=order.order_date,
                    )
                    db.session.add(expense)
                    db.session.flush()
                    order.expense_id = expense.id

            db.session.commit()
            flash("แก้ไขรายการสั่งของออนไลน์สำเร็จ", "success")
            return redirect(url_for("online_orders"))
        return render_template("add_online_order.html", form=form, order=order)

    @app.route("/online-orders/<int:order_id>/delete", methods=["POST"])
    @login_required
    def delete_online_order(order_id):
        order = OnlineOrder.query.filter_by(id=order_id, user_id=session["user_id"]).first_or_404()
        if order.expense_id:
            expense = db.session.get(Expense, order.expense_id)
            if expense:
                db.session.delete(expense)
        db.session.delete(order)
        db.session.commit()
        flash("ลบรายการสั่งของออนไลน์แล้ว", "info")
        return redirect(url_for("online_orders"))

    @app.route("/online-orders/<int:order_id>/status", methods=["POST"])
    @login_required
    def update_order_status(order_id):
        order = OnlineOrder.query.filter_by(id=order_id, user_id=session["user_id"]).first_or_404()
        new_status = request.form.get("status")
        valid_statuses = ["สั่งซื้อแล้ว", "กำลังจัดส่ง", "ได้รับแล้ว", "ยกเลิก"]

        if new_status in valid_statuses:
            order.status = new_status

            if order.status == "ยกเลิก":
                if order.expense_id:
                    expense = db.session.get(Expense, order.expense_id)
                    if expense:
                        db.session.delete(expense)
                    order.expense_id = None
            else:
                restaurant = Restaurant.query.filter_by(name="สั่งของออนไลน์").first()
                if not restaurant:
                    restaurant = Restaurant(name="สั่งของออนไลน์")
                    db.session.add(restaurant)
                    db.session.flush()
                menu = Menu.query.filter_by(restaurant_id=restaurant.id, menu_name="สั่งของออนไลน์").first()
                if not menu:
                    menu = Menu(restaurant=restaurant, menu_name="สั่งของออนไลน์", price=ZERO_MONEY)
                    db.session.add(menu)
                    db.session.flush()

                total_price = to_decimal(order.price) + to_decimal(order.shipping_cost)
                note_parts = [f"[{order.platform}] ร้าน: {order.store_name}", f"สินค้า: {order.item_name}"]
                if order.tracking_number:
                    note_parts.append(f"เลขพัสดุ: {order.tracking_number}")
                if order.note:
                    note_parts.append(f"หมายเหตุ: {order.note}")

                if order.expense_id:
                    expense = db.session.get(Expense, order.expense_id)
                    if expense:
                        expense.price = total_price
                        expense.expense_date = order.order_date
                        expense.note = " | ".join(note_parts)[:200]
                    else:
                        expense = Expense(
                            user_id=session["user_id"],
                            menu_id=menu.id,
                            price=total_price,
                            category="สั่งของออนไลน์",
                            note=" | ".join(note_parts)[:200],
                            expense_date=order.order_date,
                        )
                        db.session.add(expense)
                        db.session.flush()
                        order.expense_id = expense.id
                else:
                    expense = Expense(
                        user_id=session["user_id"],
                        menu_id=menu.id,
                        price=total_price,
                        category="สั่งของออนไลน์",
                        note=" | ".join(note_parts)[:200],
                        expense_date=order.order_date,
                    )
                    db.session.add(expense)
                    db.session.flush()
                    order.expense_id = expense.id

            db.session.commit()
            flash("อัปเดตสถานะรายการสั่งซื้อเรียบร้อย", "success")
        else:
            flash("สถานะไม่ถูกต้อง", "danger")
        return redirect(url_for("online_orders"))

    @app.route("/manage-menus")
    @login_required
    def manage_menus():
        restaurants = (
            Restaurant.query
            .options(joinedload(Restaurant.menus))
            .filter(~Restaurant.name.in_(SYSTEM_RESTAURANT_NAMES))
            .order_by(Restaurant.name.asc())
            .all()
        )
        return render_template("manage_menu.html", restaurants=restaurants)

    @app.route("/restaurants/add", methods=["POST"])
    @login_required
    def add_restaurant():
        name = request.form.get("name", "").strip()
        if not name:
            flash("กรุณากรอกชื่อร้านอาหาร", "danger")
        elif len(name) > 100:
            flash("ชื่อร้านอาหารต้องไม่เกิน 100 ตัวอักษร", "danger")
        elif _is_system_restaurant_name(name):
            flash("ไม่สามารถใช้ชื่อร้านอาหารของระบบได้", "danger")
        else:
            existing = Restaurant.query.filter(func.lower(Restaurant.name) == name.lower()).first()
            if existing:
                flash("มีร้านอาหารชื่อนี้อยู่แล้ว", "danger")
            else:
                restaurant = Restaurant(name=name)
                db.session.add(restaurant)
                db.session.commit()
                _invalidate_menu_cache()
                flash("เพิ่มร้านอาหารสำเร็จ", "success")
        return redirect(url_for("manage_menus"))

    @app.route("/restaurants/<int:restaurant_id>/edit", methods=["POST"])
    @login_required
    def edit_restaurant(restaurant_id):
        restaurant = db.session.get(Restaurant, restaurant_id)
        if not restaurant:
            abort(404)
        if _is_system_restaurant_name(restaurant.name):
            flash("ไม่สามารถแก้ไขร้านอาหารของระบบได้", "danger")
            return redirect(url_for("manage_menus"))
        name = request.form.get("name", "").strip()
        if not name:
            flash("กรุณากรอกชื่อร้านอาหาร", "danger")
        elif len(name) > 100:
            flash("ชื่อร้านอาหารต้องไม่เกิน 100 ตัวอักษร", "danger")
        elif _is_system_restaurant_name(name):
            flash("ไม่สามารถเปลี่ยนชื่อเป็นร้านอาหารของระบบได้", "danger")
        else:
            existing = Restaurant.query.filter(func.lower(Restaurant.name) == name.lower(), Restaurant.id != restaurant_id).first()
            if existing:
                flash("มีร้านอาหารชื่อนี้อยู่แล้ว", "danger")
            else:
                restaurant.name = name
                db.session.commit()
                _invalidate_menu_cache()
                flash("แก้ไขชื่อร้านอาหารสำเร็จ", "success")
        return redirect(url_for("manage_menus"))

    @app.route("/restaurants/<int:restaurant_id>/delete", methods=["POST"])
    @login_required
    def delete_restaurant(restaurant_id):
        restaurant = db.session.get(Restaurant, restaurant_id)
        if not restaurant:
            abort(404)
        if _is_system_restaurant_name(restaurant.name):
            flash("ไม่สามารถลบร้านอาหารของระบบได้", "danger")
            return redirect(url_for("manage_menus"))
        in_use = Expense.query.join(Menu).filter(Menu.restaurant_id == restaurant_id).first()
        if in_use:
            flash("ไม่สามารถลบร้านอาหารนี้ได้ เนื่องจากมีบันทึกการใช้งานในระบบแล้ว", "danger")
        else:
            db.session.delete(restaurant)
            db.session.commit()
            _invalidate_menu_cache()
            flash("ลบร้านอาหารสำเร็จ", "success")
        return redirect(url_for("manage_menus"))

    @app.route("/restaurants/<int:restaurant_id>/menus/add", methods=["POST"])
    @login_required
    def add_menu(restaurant_id):
        restaurant = db.session.get(Restaurant, restaurant_id)
        if not restaurant:
            abort(404)
        if _is_system_restaurant_name(restaurant.name):
            flash("ไม่สามารถเพิ่มเมนูในร้านอาหารของระบบได้", "danger")
            return redirect(url_for("manage_menus"))
        menu_name = request.form.get("menu_name", "").strip()
        price_val = request.form.get("price", "")
        try:
            price_str = str(price_val).strip()
            if not price_str:
                raise ValueError("empty")
            price = to_decimal(price_str)
        except (ValueError, TypeError):
            flash("ราคาเมนูต้องเป็นตัวเลขที่ถูกต้อง", "danger")
            return redirect(url_for("manage_menus"))

        if not menu_name:
            flash("กรุณากรอกชื่อเมนู", "danger")
        elif len(menu_name) > 100:
            flash("ชื่อเมนูต้องไม่เกิน 100 ตัวอักษร", "danger")
        elif price < ZERO_MONEY:
            flash("ราคาเมนูต้องไม่ต่ำกว่า 0 บาท", "danger")
        elif price > MAX_MONEY_VALUE:
            flash("ราคาเมนูต้องไม่เกิน 9,999,999,999.99 บาท", "danger")
        else:
            existing = Menu.query.filter(
                Menu.restaurant_id == restaurant_id,
                func.lower(Menu.menu_name) == menu_name.lower()
            ).first()
            if existing:
                flash("มีเมนูนี้ในร้านนี้อยู่แล้ว", "danger")
            else:
                menu = Menu(restaurant_id=restaurant_id, menu_name=menu_name, price=price)
                db.session.add(menu)
                db.session.commit()
                _invalidate_menu_cache()
                flash("เพิ่มเมนูสำเร็จ", "success")
        return redirect(url_for("manage_menus"))

    @app.route("/menus/<int:menu_id>/edit", methods=["POST"])
    @login_required
    def edit_menu(menu_id):
        menu = db.session.get(Menu, menu_id)
        if not menu:
            abort(404)
        if menu.restaurant and _is_system_restaurant_name(menu.restaurant.name):
            flash("ไม่สามารถแก้ไขเมนูของระบบได้", "danger")
            return redirect(url_for("manage_menus"))
        menu_name = request.form.get("menu_name", "").strip()
        price_val = request.form.get("price", "")
        try:
            price_str = str(price_val).strip()
            if not price_str:
                raise ValueError("empty")
            price = to_decimal(price_str)
        except (ValueError, TypeError):
            flash("ราคาเมนูต้องเป็นตัวเลขที่ถูกต้อง", "danger")
            return redirect(url_for("manage_menus"))

        if not menu_name:
            flash("กรุณากรอกชื่อเมนู", "danger")
        elif len(menu_name) > 100:
            flash("ชื่อเมนูต้องไม่เกิน 100 ตัวอักษร", "danger")
        elif price < ZERO_MONEY:
            flash("ราคาเมนูต้องไม่ต่ำกว่า 0 บาท", "danger")
        elif price > MAX_MONEY_VALUE:
            flash("ราคาเมนูต้องไม่เกิน 9,999,999,999.99 บาท", "danger")
        else:
            existing = Menu.query.filter(
                Menu.restaurant_id == menu.restaurant_id,
                func.lower(Menu.menu_name) == menu_name.lower(),
                Menu.id != menu_id
            ).first()
            if existing:
                flash("มีเมนูนี้ในร้านนี้อยู่แล้ว", "danger")
            else:
                menu.menu_name = menu_name
                menu.price = price
                db.session.commit()
                _invalidate_menu_cache()
                flash("แก้ไขเมนูสำเร็จ", "success")
        return redirect(url_for("manage_menus"))

    @app.route("/menus/<int:menu_id>/delete", methods=["POST"])
    @login_required
    def delete_menu(menu_id):
        menu = db.session.get(Menu, menu_id)
        if not menu:
            abort(404)
        if menu.restaurant and _is_system_restaurant_name(menu.restaurant.name):
            flash("ไม่สามารถลบเมนูของระบบได้", "danger")
            return redirect(url_for("manage_menus"))
        in_use = Expense.query.filter_by(menu_id=menu_id).first()
        if in_use:
            flash("ไม่สามารถลบเมนูนี้ได้ เนื่องจากมีบันทึกการใช้งานในระบบแล้ว", "danger")
        else:
            db.session.delete(menu)
            db.session.commit()
            _invalidate_menu_cache()
            flash("ลบเมนูสำเร็จ", "success")
        return redirect(url_for("manage_menus"))

    @app.route("/api/menus/<int:restaurant_id>")
    @login_required
    def api_menus(restaurant_id):
        restaurant = db.session.get(Restaurant, restaurant_id)
        if restaurant is None:
            abort(404)
        return jsonify(
            [
                {"id": menu.id, "name": menu.menu_name, "price": to_money_float(menu.price)}
                for menu in restaurant.menus
            ]
        )


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
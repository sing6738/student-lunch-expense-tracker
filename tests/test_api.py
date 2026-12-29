import datetime
import os
import tempfile
import unittest

import app as app_module
from models import db, Menu, Restaurant, User


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self._orig_db_url = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = f"sqlite:///{self.db_path}"

        self.app = app_module.create_app()
        self.app.config.update(
            TESTING=True,
            JWT_SECRET_KEY="test-jwt-secret",
            SECRET_KEY="test-secret",
        )
        self.client = self.app.test_client()

        with self.app.app_context():
            self.user = User(username="alice", email="alice@example.com", daily_budget=200.0)
            self.user.set_password("secret123")
            self.other_user = User(username="bob", email="bob@example.com", daily_budget=150.0)
            self.other_user.set_password("secret123")
            db.session.add_all([self.user, self.other_user])
            db.session.commit()

            self.rice_shop = Restaurant.query.filter_by(name="ข้าวราดแกง").first()
            self.noodle_shop = Restaurant.query.filter_by(name="ก๋วยเตี๋ยว").first()
            self.rice_menu = Menu.query.filter_by(restaurant_id=self.rice_shop.id).first()
            self.noodle_menu = Menu.query.filter_by(restaurant_id=self.noodle_shop.id).first()

            self.user_id = self.user.id
            self.rice_menu_id = self.rice_menu.id
            self.noodle_menu_id = self.noodle_menu.id
            self.rice_shop_id = self.rice_shop.id
            self.noodle_shop_id = self.noodle_shop.id

        login_res = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "secret123"},
        )
        self.assertEqual(login_res.status_code, 200)
        self.token = login_res.get_json()["data"]["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
        os.close(self.db_fd)
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
        if self._orig_db_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = self._orig_db_url

    def test_invalid_json_returns_400(self):
        res = self.client.post(
            "/api/auth/login",
            data="{bad json",
            content_type="application/json",
        )
        self.assertEqual(res.status_code, 400)
        self.assertFalse(res.get_json()["success"])

    def test_register_validation_and_normalization(self):
        short_pw = self.client.post(
            "/api/auth/register",
            json={"username": "charlie", "email": "Charlie@Example.com", "password": "123"},
        )
        self.assertEqual(short_pw.status_code, 400)

        ok = self.client.post(
            "/api/auth/register",
            json={"username": " charlie ", "email": " Charlie@Example.com ", "password": "password123"},
        )
        self.assertEqual(ok.status_code, 201)

        dup_email = self.client.post(
            "/api/auth/register",
            json={"username": "charlie2", "email": "charlie@example.com", "password": "password123"},
        )
        self.assertEqual(dup_email.status_code, 400)

    def test_create_expense_validation(self):
        bad_amount = self.client.post(
            "/api/expenses",
            headers=self.headers,
            json={"menu_id": self.rice_menu_id, "amount": -10, "category": "rice", "date": "2026-12-20"},
        )
        self.assertEqual(bad_amount.status_code, 400)

        zero_amount = self.client.post(
            "/api/expenses",
            headers=self.headers,
            json={"menu_id": self.rice_menu_id, "amount": 0, "category": "rice", "date": "2026-12-20"},
        )
        self.assertEqual(zero_amount.status_code, 400)

        missing_menu = self.client.post(
            "/api/expenses",
            headers=self.headers,
            json={"menu_id": 999999, "amount": 45, "category": "rice", "date": "2026-12-20"},
        )
        self.assertEqual(missing_menu.status_code, 400)

        bad_date = self.client.post(
            "/api/expenses",
            headers=self.headers,
            json={"menu_id": self.rice_menu_id, "amount": 45, "category": "rice", "date": "20-12-2026"},
        )
        self.assertEqual(bad_date.status_code, 400)

    def test_expense_filters_and_pagination_clamping(self):
        items = [
            {"menu_id": self.rice_menu_id, "amount": 40, "category": "rice", "date": "2026-12-01", "note": "lunch 1"},
            {"menu_id": self.noodle_menu_id, "amount": 35, "category": "noodle", "date": "2026-12-05", "note": "lunch 2"},
            {"menu_id": self.rice_menu_id, "amount": 50, "category": "rice", "date": "2026-12-10", "note": "lunch 3"},
        ]
        batch_res = self.client.post("/api/expenses/batch", headers=self.headers, json={"expenses": items})
        self.assertEqual(batch_res.status_code, 201)
        self.assertEqual(len(batch_res.get_json()["data"]["ids"]), 3)

        # Filter by category
        cat_res = self.client.get("/api/expenses?category=noodle", headers=self.headers)
        self.assertEqual(cat_res.status_code, 200)
        self.assertEqual(len(cat_res.get_json()["data"]), 1)
        self.assertEqual(cat_res.get_json()["data"][0]["category"], "noodle")

        # Filter by restaurant_id
        rest_res = self.client.get(f"/api/expenses?restaurant_id={self.rice_shop_id}", headers=self.headers)
        self.assertEqual(rest_res.status_code, 200)
        self.assertEqual(len(rest_res.get_json()["data"]), 2)

        # Filter by date range
        date_res = self.client.get(
            "/api/expenses?date_from=2026-12-02&date_to=2026-12-09",
            headers=self.headers,
        )
        self.assertEqual(date_res.status_code, 200)
        self.assertEqual(len(date_res.get_json()["data"]), 1)
        self.assertEqual(date_res.get_json()["data"][0]["date"], "2026-12-05")

        # Invalid filter date returns 400
        bad_filter = self.client.get("/api/expenses?date_from=not-a-date", headers=self.headers)
        self.assertEqual(bad_filter.status_code, 400)

        # Pagination per_page is clamped to 100
        page_res = self.client.get("/api/expenses?page=0&per_page=99999", headers=self.headers)
        self.assertEqual(page_res.status_code, 200)
        self.assertEqual(page_res.get_json()["meta"]["page"], 1)
        self.assertEqual(page_res.get_json()["meta"]["per_page"], 100)

    def test_csv_export_sanitizes_formula_injection(self):
        self.client.post(
            "/api/expenses",
            headers=self.headers,
            json={
                "menu_id": self.rice_menu_id,
                "amount": 45,
                "category": "rice",
                "date": "2026-12-12",
                "note": "=CMD|' /C calc'!A0",
            },
        )
        export_res = self.client.get("/api/expenses/export", headers=self.headers)
        self.assertEqual(export_res.status_code, 200)
        csv_text = export_res.data.decode("utf-8-sig")
        self.assertIn("'=CMD|' /C calc'!A0", csv_text)

    def test_budget_and_monthly_budget_validation(self):
        bad_budget = self.client.put("/api/budget", headers=self.headers, json={"daily_budget": -50})
        self.assertEqual(bad_budget.status_code, 400)

        bad_type = self.client.put("/api/budget", headers=self.headers, json={"daily_budget": "abc"})
        self.assertEqual(bad_type.status_code, 400)

        ok_budget = self.client.put("/api/budget", headers=self.headers, json={"daily_budget": 180})
        self.assertEqual(ok_budget.status_code, 200)

        # Unset (None) or zero daily_budget must never report is_over_budget=True even when spent_today > 0
        from models import Expense, bangkok_today
        with self.app.app_context():
            db.session.add(
                Expense(
                    user_id=self.user_id,
                    menu_id=self.rice_menu_id,
                    price=50,
                    category="rice",
                    expense_date=bangkok_today(),
                )
            )
            db.session.commit()

        for unset_val in (None, 0):
            upd_unset = self.client.put("/api/budget", headers=self.headers, json={"daily_budget": unset_val})
            self.assertEqual(upd_unset.status_code, 200)
            b_res = self.client.get("/api/budget", headers=self.headers)
            self.assertEqual(b_res.status_code, 200)
            b_data = b_res.get_json()["data"]
            self.assertEqual(b_data["spent_today"], 50.0)
            self.assertFalse(b_data["is_over_budget"], f"Expected is_over_budget=False for daily_budget={unset_val}")

        # Positive daily_budget below spent_today reports True; above reports False
        self.assertEqual(self.client.put("/api/budget", headers=self.headers, json={"daily_budget": 40}).status_code, 200)
        self.assertTrue(self.client.get("/api/budget", headers=self.headers).get_json()["data"]["is_over_budget"])
        self.assertEqual(self.client.put("/api/budget", headers=self.headers, json={"daily_budget": 180}).status_code, 200)
        self.assertFalse(self.client.get("/api/budget", headers=self.headers).get_json()["data"]["is_over_budget"])

        bad_month = self.client.get("/api/monthly-budget/summary?year=2026&month=13", headers=self.headers)
        self.assertEqual(bad_month.status_code, 400)

        ok_mb = self.client.put(
            "/api/monthly-budget",
            headers=self.headers,
            json={"year": 2026, "month": 12, "monthly_income": 5000, "fixed_internet": 500},
        )
        self.assertEqual(ok_mb.status_code, 200)

        summary_res = self.client.get("/api/monthly-budget/summary?year=2026&month=12", headers=self.headers)
        self.assertEqual(summary_res.status_code, 200)
        self.assertEqual(summary_res.get_json()["data"]["remaining_for_variable"], 4500.0)

    def test_profile_duplicate_email_and_password_validation(self):
        dup_email = self.client.put("/api/profile", headers=self.headers, json={"email": "bob@example.com"})
        self.assertEqual(dup_email.status_code, 400)

        short_pw = self.client.put("/api/profile", headers=self.headers, json={"password": "123"})
        self.assertEqual(short_pw.status_code, 400)

        neg_price = self.client.put("/api/profile", headers=self.headers, json={"wishlist_price": -100})
        self.assertEqual(neg_price.status_code, 400)

        ok_profile = self.client.put(
            "/api/profile",
            headers=self.headers,
            json={"wishlist_name": "AirPods", "wishlist_price": None},
        )
        self.assertEqual(ok_profile.status_code, 200)

    def test_order_validation(self):
        missing_fields = self.client.post(
            "/api/orders",
            headers=self.headers,
            json={"platform": "Shopee", "price": 100},
        )
        self.assertEqual(missing_fields.status_code, 400)

        neg_price = self.client.post(
            "/api/orders",
            headers=self.headers,
            json={"platform": "Shopee", "store_name": "Store", "item_name": "Case", "price": -5},
        )
        self.assertEqual(neg_price.status_code, 400)

        ok_order = self.client.post(
            "/api/orders",
            headers=self.headers,
            json={
                "platform": "Shopee",
                "store_name": "Store",
                "item_name": "Case",
                "price": 120,
                "shipping_cost": 20,
                "date": datetime.date.today().isoformat(),
            },
        )
        self.assertEqual(ok_order.status_code, 201)

    def test_auth_refresh_and_unauthorized(self):
        no_tok = self.client.get("/api/auth/me")
        self.assertEqual(no_tok.status_code, 401)

        refresh_res = self.client.post("/api/auth/refresh", headers=self.headers)
        self.assertEqual(refresh_res.status_code, 200)
        new_token = refresh_res.get_json()["data"]["token"]
        self.assertTrue(bool(new_token))

        me_res = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_token}"})
        self.assertEqual(me_res.status_code, 200)

    def test_restaurant_and_menu_crud_with_conflict_guard(self):
        # Create restaurant
        r_res = self.client.post("/api/restaurants", headers=self.headers, json={"name": "ร้านทดสอบ"})
        self.assertEqual(r_res.status_code, 201)
        rid = r_res.get_json()["data"]["id"]

        # Duplicate name rejected
        dup_r = self.client.post("/api/restaurants", headers=self.headers, json={"name": "ร้านทดสอบ"})
        self.assertEqual(dup_r.status_code, 400)

        # Rename restaurant
        upd_r = self.client.put(f"/api/restaurants/{rid}", headers=self.headers, json={"name": "ร้านทดสอบ 2"})
        self.assertEqual(upd_r.status_code, 200)
        self.assertEqual(upd_r.get_json()["data"]["name"], "ร้านทดสอบ 2")

        # Create menu
        m_res = self.client.post(
            f"/api/restaurants/{rid}/menus",
            headers=self.headers,
            json={"name": "ข้าวผัด", "price": 50},
        )
        self.assertEqual(m_res.status_code, 201)
        mid = m_res.get_json()["data"]["id"]

        # Update menu
        upd_m = self.client.put(f"/api/menus/{mid}", headers=self.headers, json={"name": "ข้าวผัดพิเศษ", "price": 60})
        self.assertEqual(upd_m.status_code, 200)
        self.assertEqual(upd_m.get_json()["data"]["price"], 60.0)

        # Create expense referencing menu -> delete should return 409
        e_res = self.client.post(
            "/api/expenses",
            headers=self.headers,
            json={"menu_id": mid, "amount": 60, "category": "rice", "date": datetime.date.today().isoformat()},
        )
        self.assertEqual(e_res.status_code, 201)
        eid = e_res.get_json()["data"]["id"]

        self.assertEqual(self.client.delete(f"/api/menus/{mid}", headers=self.headers).status_code, 409)
        self.assertEqual(self.client.delete(f"/api/restaurants/{rid}", headers=self.headers).status_code, 409)

        # Delete expense -> menu and restaurant can now be deleted
        self.assertEqual(self.client.delete(f"/api/expenses/{eid}", headers=self.headers).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/menus/{mid}", headers=self.headers).status_code, 200)
        self.assertEqual(self.client.delete(f"/api/restaurants/{rid}", headers=self.headers).status_code, 200)

    def test_online_order_expense_auto_sync(self):
        today_str = datetime.date.today().isoformat()
        create_res = self.client.post(
            "/api/orders",
            headers=self.headers,
            json={
                "platform": "Shopee",
                "store_name": "GadgetStore",
                "item_name": "USB Cable",
                "price": 100,
                "shipping_cost": 25,
                "date": today_str,
            },
        )
        self.assertEqual(create_res.status_code, 201)
        oid = create_res.get_json()["data"]["id"]
        eid = create_res.get_json()["data"]["expense_id"]
        self.assertIsNotNone(eid)

        # Linked expense has total = 125 and category 'online'
        exp_res = self.client.get(f"/api/expenses/{eid}", headers=self.headers)
        self.assertEqual(exp_res.status_code, 200)
        self.assertEqual(exp_res.get_json()["data"]["amount"], 125.0)
        self.assertEqual(exp_res.get_json()["data"]["category"], "online")

        # Updating price updates linked expense
        upd_res = self.client.put(f"/api/orders/{oid}", headers=self.headers, json={"price": 150})
        self.assertEqual(upd_res.status_code, 200)
        self.assertEqual(self.client.get(f"/api/expenses/{eid}", headers=self.headers).get_json()["data"]["amount"], 175.0)

        # Cancelling order removes linked expense
        cancel_res = self.client.put(f"/api/orders/{oid}", headers=self.headers, json={"status": "cancelled"})
        self.assertEqual(cancel_res.status_code, 200)
        self.assertIsNone(cancel_res.get_json()["data"]["expense_id"])
        self.assertEqual(self.client.get(f"/api/expenses/{eid}", headers=self.headers).status_code, 404)

        # Re-opening order recreates linked expense, deleting order cleans it up
        reopen_res = self.client.put(f"/api/orders/{oid}", headers=self.headers, json={"status": "ordered"})
        new_eid = reopen_res.get_json()["data"]["expense_id"]
        self.assertIsNotNone(new_eid)
        self.assertEqual(self.client.delete(f"/api/orders/{oid}", headers=self.headers).status_code, 200)
        self.assertEqual(self.client.get(f"/api/expenses/{new_eid}", headers=self.headers).status_code, 404)

    def test_category_normalization_and_analytics_insights(self):
        from models import Expense
        today = datetime.date.today()
        with self.app.app_context():
            # Insert one legacy Thai category and one canonical English category
            db.session.add_all([
                Expense(user_id=self.user_id, menu_id=self.rice_menu_id, price=40, category="อาหาร", expense_date=today),
                Expense(user_id=self.user_id, menu_id=self.rice_menu_id, price=60, category="rice", expense_date=today),
            ])
            db.session.commit()

        # Filtering by canonical 'rice' should match BOTH legacy 'อาหาร' and 'rice'
        list_res = self.client.get("/api/expenses?category=rice", headers=self.headers)
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(len(list_res.get_json()["data"]), 2)

        # Categories endpoint merges both into one 'rice' bucket = 100
        cat_res = self.client.get("/api/analytics/categories?days=7", headers=self.headers)
        self.assertEqual(cat_res.status_code, 200)
        cats = {row["category"]: row["amount"] for row in cat_res.get_json()["data"]}
        self.assertEqual(cats.get("rice"), 100.0)

        # Insights endpoint returns top menus & top restaurants
        ins_res = self.client.get("/api/analytics/insights?days=30", headers=self.headers)
        self.assertEqual(ins_res.status_code, 200)
        ins = ins_res.get_json()["data"]
        self.assertEqual(len(ins["top_menus"]), 1)
        self.assertEqual(ins["top_menus"][0]["count"], 2)
        self.assertEqual(ins["top_restaurants"][0]["total"], 100.0)

    def test_telegram_link_code_flow(self):
        status_res = self.client.get("/api/profile/telegram-status", headers=self.headers)
        self.assertEqual(status_res.status_code, 200)
        self.assertFalse(status_res.get_json()["data"]["linked"])

        code_res = self.client.post("/api/profile/telegram-code", headers=self.headers)
        self.assertEqual(code_res.status_code, 201)
        code = code_res.get_json()["data"]["code"]
        self.assertEqual(len(code), 6)

        unlink_res = self.client.delete("/api/profile/telegram-link", headers=self.headers)
        self.assertEqual(unlink_res.status_code, 200)

    def test_auth_rate_limit_and_production_csp(self):
        from api import _rate_limit_buckets, AUTH_RATE_LIMIT_MAX
        orig_testing = self.app.config["TESTING"]
        orig_render = os.environ.get("RENDER")
        _rate_limit_buckets.clear()
        try:
            os.environ["RENDER"] = "1"
            self.app.config["TESTING"] = False
            self.app.debug = False
            resp = self.client.get("/")
            csp = resp.headers.get("Content-Security-Policy", "")
            self.assertNotIn("localhost:5173", csp)
            self.assertNotIn("'unsafe-eval'", csp)
            self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
            resp.close()

            for _ in range(AUTH_RATE_LIMIT_MAX):
                r = self.client.post(
                    "/api/auth/login",
                    json={"username": "alice", "password": "wrong"},
                    environ_overrides={"REMOTE_ADDR": "10.0.0.99"},
                )
                self.assertEqual(r.status_code, 401)
            limited = self.client.post(
                "/api/auth/login",
                json={"username": "alice", "password": "wrong"},
                environ_overrides={"REMOTE_ADDR": "10.0.0.99"},
            )
            self.assertEqual(limited.status_code, 429)
        finally:
            _rate_limit_buckets.clear()
            self.app.config["TESTING"] = orig_testing
            if orig_render is None:
                os.environ.pop("RENDER", None)
            else:
                os.environ["RENDER"] = orig_render

    def test_system_restaurants_hidden_and_guarded(self):
        from models import Expense, SYSTEM_RESTAURANT_NAMES, bangkok_today

        today = bangkok_today()
        today_str = today.isoformat()

        # Create an online order (creates/uses "สั่งของออนไลน์")
        order_res = self.client.post(
            "/api/orders",
            headers=self.headers,
            json={
                "platform": "Shopee",
                "store_name": "TestShop",
                "item_name": "Notebook",
                "price": 120,
                "shipping_cost": 0,
                "date": today_str,
            },
        )
        self.assertEqual(order_res.status_code, 201)

        # Create "Telegram Bot" system restaurant + sentinel menu + expense, plus a normal expense
        with self.app.app_context():
            online_rest = Restaurant.query.filter_by(name=SYSTEM_RESTAURANT_NAMES[0]).first()
            self.assertIsNotNone(online_rest)
            online_menu = Menu.query.filter_by(restaurant_id=online_rest.id).first()
            self.assertIsNotNone(online_menu)

            tg_rest = Restaurant.query.filter_by(name=SYSTEM_RESTAURANT_NAMES[1]).first()
            if not tg_rest:
                tg_rest = Restaurant(name=SYSTEM_RESTAURANT_NAMES[1])
                db.session.add(tg_rest)
                db.session.flush()
            tg_menu = Menu.query.filter_by(restaurant_id=tg_rest.id).first()
            if not tg_menu:
                tg_menu = Menu(restaurant_id=tg_rest.id, menu_name="รายการจากแชต", price=0)
                db.session.add(tg_menu)
                db.session.flush()

            db.session.add_all([
                Expense(user_id=self.user_id, menu_id=tg_menu.id, price=75, category="rice", expense_date=today),
                Expense(user_id=self.user_id, menu_id=self.rice_menu_id, price=45, category="rice", expense_date=today),
            ])
            db.session.commit()

            online_rest_id = online_rest.id
            online_menu_id = online_menu.id
            tg_rest_id = tg_rest.id
            tg_menu_id = tg_menu.id

        # System restaurants must not appear in GET /api/restaurants
        list_res = self.client.get("/api/restaurants", headers=self.headers)
        self.assertEqual(list_res.status_code, 200)
        rest_names = {r["name"] for r in list_res.get_json()["data"]}
        for sys_name in SYSTEM_RESTAURANT_NAMES:
            self.assertNotIn(sys_name, rest_names)

        # Creating, renaming to, mutating, or deleting system restaurants/menus is forbidden (400/403)
        for sys_name in (*SYSTEM_RESTAURANT_NAMES, "telegram bot"):
            create_sys = self.client.post("/api/restaurants", headers=self.headers, json={"name": sys_name})
            self.assertIn(create_sys.status_code, (400, 403))

        for sys_rid in (online_rest_id, tg_rest_id):
            self.assertIn(
                self.client.put(f"/api/restaurants/{sys_rid}", headers=self.headers, json={"name": "RenameTry"}).status_code,
                (400, 403),
            )
            self.assertIn(
                self.client.delete(f"/api/restaurants/{sys_rid}", headers=self.headers).status_code,
                (400, 403),
            )
            self.assertIn(
                self.client.post(f"/api/restaurants/{sys_rid}/menus", headers=self.headers, json={"name": "Bad", "price": 10}).status_code,
                (400, 403),
            )

        self.assertIn(
            self.client.put(f"/api/restaurants/{self.rice_shop_id}", headers=self.headers, json={"name": "Telegram Bot"}).status_code,
            (400, 403),
        )

        for sys_mid in (online_menu_id, tg_menu_id):
            self.assertIn(
                self.client.put(f"/api/menus/{sys_mid}", headers=self.headers, json={"name": "Hack", "price": 1}).status_code,
                (400, 403),
            )
            self.assertIn(
                self.client.delete(f"/api/menus/{sys_mid}", headers=self.headers).status_code,
                (400, 403),
            )

        # System restaurants/menus must be excluded from /api/analytics/insights
        ins_res = self.client.get("/api/analytics/insights?days=30", headers=self.headers)
        self.assertEqual(ins_res.status_code, 200)
        ins = ins_res.get_json()["data"]
        top_rest_names = {r["name"] for r in ins["top_restaurants"]}
        top_menu_rests = {m["restaurant"] for m in ins["top_menus"]}
        for sys_name in SYSTEM_RESTAURANT_NAMES:
            self.assertNotIn(sys_name, top_rest_names)
            self.assertNotIn(sys_name, top_menu_rests)
        self.assertIn("ข้าวราดแกง", top_rest_names)

    def test_monthly_budget_deficit_exact_negative_values(self):
        from models import Expense

        ok_mb = self.client.put(
            "/api/monthly-budget",
            headers=self.headers,
            json={
                "year": 2026,
                "month": 12,
                "monthly_income": 3000,
                "fixed_rent": 3500,
                "fixed_internet": 500,
            },
        )
        self.assertEqual(ok_mb.status_code, 200)

        with self.app.app_context():
            db.session.add(
                Expense(
                    user_id=self.user_id,
                    menu_id=self.rice_menu_id,
                    price=200,
                    category="rice",
                    expense_date=datetime.date(2026, 12, 10),
                )
            )
            db.session.commit()

        summary_res = self.client.get("/api/monthly-budget/summary?year=2026&month=12", headers=self.headers)
        self.assertEqual(summary_res.status_code, 200)
        data = summary_res.get_json()["data"]
        self.assertEqual(data["total_income"], 3000.0)
        self.assertEqual(data["total_fixed"], 4000.0)
        self.assertEqual(data["remaining_for_variable"], 0.0)
        self.assertEqual(data["net_after_fixed"], -1000.0)
        self.assertEqual(data["total_spent_variable"], 200.0)
        self.assertEqual(data["remaining_balance"], -1200.0)

    def test_orders_date_parity_and_validation_limits(self):
        # POST with order_date returns both date and order_date in GET
        create_res = self.client.post(
            "/api/orders",
            headers=self.headers,
            json={
                "platform": "Shopee",
                "store_name": "PaperStore",
                "item_name": "Pen Set",
                "price": 80,
                "shipping_cost": 15,
                "order_date": "2026-12-20",
            },
        )
        self.assertEqual(create_res.status_code, 201)
        oid = create_res.get_json()["data"]["id"]

        list_res = self.client.get("/api/orders", headers=self.headers)
        self.assertEqual(list_res.status_code, 200)
        order = list_res.get_json()["data"][0]
        self.assertEqual(order["date"], "2026-12-20")
        self.assertEqual(order["order_date"], "2026-12-20")

        # PUT accepts order_date and date
        upd_order_date = self.client.put(
            f"/api/orders/{oid}",
            headers=self.headers,
            json={"order_date": "2026-12-21"},
        )
        self.assertEqual(upd_order_date.status_code, 200)
        order = self.client.get("/api/orders", headers=self.headers).get_json()["data"][0]
        self.assertEqual(order["date"], "2026-12-21")
        self.assertEqual(order["order_date"], "2026-12-21")

        upd_date = self.client.put(
            f"/api/orders/{oid}",
            headers=self.headers,
            json={"date": "2026-12-22"},
        )
        self.assertEqual(upd_date.status_code, 200)
        order = self.client.get("/api/orders", headers=self.headers).get_json()["data"][0]
        self.assertEqual(order["date"], "2026-12-22")
        self.assertEqual(order["order_date"], "2026-12-22")

        # Overlong VARCHAR inputs rejected with HTTP 400
        base = {
            "platform": "Shopee",
            "store_name": "ValidStore",
            "item_name": "ValidItem",
            "price": 50,
            "date": "2026-12-22",
        }
        overlong_cases = [
            {"platform": "P" * 51},
            {"store_name": "S" * 101},
            {"item_name": "I" * 101},
            {"tracking_number": "T" * 101},
            {"note": "N" * 201},
        ]
        for override in overlong_cases:
            r_post = self.client.post("/api/orders", headers=self.headers, json={**base, **override})
            self.assertEqual(r_post.status_code, 400, f"POST should reject {override}")
            r_put = self.client.put(f"/api/orders/{oid}", headers=self.headers, json=override)
            self.assertEqual(r_put.status_code, 400, f"PUT should reject {override}")

        # Invalid status, empty date string, and bool numeric values rejected with HTTP 400
        invalid_cases = [
            {"status": "not-a-valid-status"},
            {"price": True},
            {"shipping_cost": False},
            {"date": ""},
            {"order_date": ""},
        ]
        for override in invalid_cases:
            post_payload = {**base, **override}
            if "order_date" in override:
                post_payload.pop("date", None)
            r_post = self.client.post("/api/orders", headers=self.headers, json=post_payload)
            self.assertEqual(r_post.status_code, 400, f"POST should reject {post_payload}")
            r_put = self.client.put(f"/api/orders/{oid}", headers=self.headers, json=override)
            self.assertEqual(r_put.status_code, 400, f"PUT should reject {override}")

        # Both date and order_date empty should also return 400
        both_empty = {**base, "date": "", "order_date": ""}
        self.assertEqual(self.client.post("/api/orders", headers=self.headers, json=both_empty).status_code, 400)
        self.assertEqual(self.client.put(f"/api/orders/{oid}", headers=self.headers, json={"date": "", "order_date": ""}).status_code, 400)

    def test_analytics_summary_excludes_future_and_export_bangkok_thai(self):
        from models import Expense, bangkok_today

        today = bangkok_today()
        tomorrow = today + datetime.timedelta(days=1)

        with self.app.app_context():
            db.session.add_all([
                Expense(
                    user_id=self.user_id,
                    menu_id=self.rice_menu_id,
                    price=55,
                    category="rice",
                    note="=SUM(A1:A2)",
                    expense_date=today,
                ),
                Expense(
                    user_id=self.user_id,
                    menu_id=self.noodle_menu_id,
                    price=999,
                    category="noodle",
                    note="future expense",
                    expense_date=tomorrow,
                ),
            ])
            db.session.commit()

        summary_res = self.client.get("/api/analytics/summary", headers=self.headers)
        self.assertEqual(summary_res.status_code, 200)
        summary = summary_res.get_json()["data"]
        self.assertEqual(summary["spent_today"], 55.0)
        self.assertEqual(summary["spent_month"], 55.0)

        export_res = self.client.get("/api/expenses/export", headers=self.headers)
        self.assertEqual(export_res.status_code, 200)
        disposition = export_res.headers.get("Content-Disposition", "")
        self.assertIn(f"expenses-{today.isoformat()}.csv", disposition)
        csv_text = export_res.data.decode("utf-8-sig")
        self.assertIn("'=SUM(A1:A2)", csv_text)
        self.assertIn("ข้าว/อาหารจานเดียว", csv_text)
        self.assertIn("ก๋วยเตี๋ยว/เส้น", csv_text)

    def test_legacy_history_export_sanitizes_csv_and_api_404_is_json(self):
        from models import Expense, bangkok_today

        with self.app.app_context():
            evil_rest = Restaurant(name="=CMD|' /C calc'!A0")
            db.session.add(evil_rest)
            db.session.flush()
            evil_menu = Menu(restaurant_id=evil_rest.id, menu_name='+HYPERLINK("http://evil")', price=10)
            db.session.add(evil_menu)
            db.session.flush()
            db.session.add(
                Expense(
                    user_id=self.user_id,
                    menu_id=evil_menu.id,
                    price=10,
                    category="อาหาร",
                    expense_date=bangkok_today(),
                )
            )
            db.session.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = self.user_id

        legacy_export = self.client.get("/legacy/history/export")
        self.assertEqual(legacy_export.status_code, 200)
        csv_text = legacy_export.data.decode("utf-8-sig")
        self.assertIn("'=CMD|' /C calc'!A0", csv_text)
        self.assertIn("'+HYPERLINK(", csv_text)

        not_found = self.client.get("/api/route-that-does-not-exist")
        self.assertEqual(not_found.status_code, 404)
        self.assertTrue(not_found.is_json)
        body = not_found.get_json()
        self.assertFalse(body["success"])
        self.assertEqual(body["error"]["code"], "NOT_FOUND")

    def test_numeric_money_columns_precision_and_no_float_drift(self):
        from decimal import Decimal
        import sqlalchemy as sa
        from models import Expense, MonthlyBudget, OnlineOrder, bangkok_today

        # 1. Inspect all 13 money columns across all 5 models
        expected_columns = [
            (User, "daily_budget"),
            (User, "wishlist_price"),
            (Menu, "price"),
            (Expense, "price"),
            (OnlineOrder, "price"),
            (OnlineOrder, "shipping_cost"),
            (MonthlyBudget, "monthly_income"),
            (MonthlyBudget, "fixed_internet"),
            (MonthlyBudget, "fixed_phone"),
            (MonthlyBudget, "fixed_water"),
            (MonthlyBudget, "fixed_electric"),
            (MonthlyBudget, "fixed_rent"),
            (MonthlyBudget, "fixed_other"),
        ]
        self.assertEqual(len(expected_columns), 13)
        for model_cls, col_name in expected_columns:
            col = model_cls.__table__.columns[col_name]
            self.assertIsInstance(
                col.type,
                sa.Numeric,
                f"{model_cls.__name__}.{col_name} must use Numeric, got {col.type!r}",
            )
            self.assertEqual(col.type.precision, 12, f"{model_cls.__name__}.{col_name} precision")
            self.assertEqual(col.type.scale, 2, f"{model_cls.__name__}.{col_name} scale")
            self.assertTrue(col.type.asdecimal, f"{model_cls.__name__}.{col_name} asdecimal")

        today = bangkok_today()
        today_str = today.isoformat()

        # 2. Set daily budget to 1.00 and insert 0.10 + 0.20 expenses (classic IEEE-754 float drift case)
        self.assertEqual(
            self.client.put("/api/budget", headers=self.headers, json={"daily_budget": 1.00}).status_code,
            200,
        )
        for amt in (0.10, 0.20):
            res = self.client.post(
                "/api/expenses",
                headers=self.headers,
                json={"menu_id": self.rice_menu_id, "amount": amt, "category": "rice", "date": today_str},
            )
            self.assertEqual(res.status_code, 201)

        # Verify exact 0.3 (no 0.30000000000000004) in /api/budget and /api/analytics/summary
        budget_data = self.client.get("/api/budget", headers=self.headers).get_json()["data"]
        self.assertEqual(budget_data["spent_today"], 0.3)
        self.assertEqual(repr(budget_data["spent_today"]), "0.3")
        self.assertEqual(budget_data["remaining_today"], 0.7)
        self.assertEqual(repr(budget_data["remaining_today"]), "0.7")

        summary_data = self.client.get("/api/analytics/summary", headers=self.headers).get_json()["data"]
        self.assertEqual(summary_data["spent_today"], 0.3)
        self.assertEqual(repr(summary_data["spent_today"]), "0.3")
        self.assertEqual(summary_data["spent_month"], 0.3)
        self.assertEqual(repr(summary_data["spent_month"]), "0.3")

        # 3. Create MonthlyBudget with .10 / .20 fixed expenses and verify exact Decimal math
        mb_res = self.client.put(
            "/api/monthly-budget",
            headers=self.headers,
            json={
                "year": today.year,
                "month": today.month,
                "monthly_income": 1.00,
                "fixed_internet": 0.10,
                "fixed_phone": 0.20,
            },
        )
        self.assertEqual(mb_res.status_code, 200)

        mb_summary = self.client.get(
            f"/api/monthly-budget/summary?year={today.year}&month={today.month}",
            headers=self.headers,
        ).get_json()["data"]
        self.assertEqual(mb_summary["total_fixed"], 0.3)
        self.assertEqual(repr(mb_summary["total_fixed"]), "0.3")
        self.assertEqual(mb_summary["remaining_for_variable"], 0.7)
        self.assertEqual(mb_summary["net_after_fixed"], 0.7)
        self.assertEqual(mb_summary["total_spent_variable"], 0.3)
        self.assertEqual(mb_summary["remaining_balance"], 0.4)
        self.assertEqual(repr(mb_summary["remaining_balance"]), "0.4")

        # 4. Create OnlineOrder (price=0.10, shipping_cost=0.20) -> linked expense = 0.3 exact
        order_res = self.client.post(
            "/api/orders",
            headers=self.headers,
            json={
                "platform": "Shopee",
                "store_name": "DecimalShop",
                "item_name": "Precision Pen",
                "price": 0.10,
                "shipping_cost": 0.20,
                "date": today_str,
            },
        )
        self.assertEqual(order_res.status_code, 201)
        linked_eid = order_res.get_json()["data"]["expense_id"]
        self.assertIsNotNone(linked_eid)

        orders_list = self.client.get("/api/orders", headers=self.headers).get_json()["data"]
        self.assertEqual(len(orders_list), 1)
        self.assertEqual(orders_list[0]["price"], 0.1)
        self.assertEqual(orders_list[0]["shipping_cost"], 0.2)

        linked_exp = self.client.get(f"/api/expenses/{linked_eid}", headers=self.headers).get_json()["data"]
        self.assertEqual(linked_exp["amount"], 0.3)
        self.assertEqual(repr(linked_exp["amount"]), "0.3")

        # Combined totals across 0.10 + 0.20 + 0.30 = 0.60 with zero float drift
        budget_after = self.client.get("/api/budget", headers=self.headers).get_json()["data"]
        self.assertEqual(budget_after["spent_today"], 0.6)
        self.assertEqual(budget_after["remaining_today"], 0.4)

        summary_after = self.client.get("/api/analytics/summary", headers=self.headers).get_json()["data"]
        self.assertEqual(summary_after["spent_today"], 0.6)
        self.assertEqual(summary_after["spent_month"], 0.6)

        mb_after = self.client.get(
            f"/api/monthly-budget/summary?year={today.year}&month={today.month}",
            headers=self.headers,
        ).get_json()["data"]
        self.assertEqual(mb_after["total_spent_variable"], 0.6)
        self.assertEqual(mb_after["remaining_balance"], 0.1)
        self.assertEqual(repr(mb_after["remaining_balance"]), "0.1")

        # Confirm ORM loads true Decimal instances
        with self.app.app_context():
            exp_obj = db.session.get(Expense, linked_eid)
            self.assertIsInstance(exp_obj.price, Decimal)
            self.assertEqual(exp_obj.price, Decimal("0.30"))

        # 5. Out-of-range and extreme values (>= 10**10, 1e30, "1e30", "9"*30) must return HTTP 400 (never 500)
        order_id = orders_list[0]["id"]
        for overflow in (10**10, 1e30, "1e30", "9" * 30):
            self.assertEqual(
                self.client.post(
                    "/api/expenses",
                    headers=self.headers,
                    json={"menu_id": self.rice_menu_id, "amount": overflow, "category": "rice", "date": today_str},
                ).status_code,
                400,
                f"POST /api/expenses should reject {overflow!r} with 400",
            )
            self.assertEqual(
                self.client.put("/api/budget", headers=self.headers, json={"daily_budget": overflow}).status_code,
                400,
                f"PUT /api/budget should reject {overflow!r} with 400",
            )
            self.assertEqual(
                self.client.post(
                    "/api/orders",
                    headers=self.headers,
                    json={
                        "platform": "Shopee",
                        "store_name": "BigShop",
                        "item_name": "TooExpensive",
                        "price": overflow,
                        "shipping_cost": 0,
                        "date": today_str,
                    },
                ).status_code,
                400,
                f"POST /api/orders should reject {overflow!r} with 400",
            )
            self.assertEqual(
                self.client.put(
                    "/api/monthly-budget",
                    headers=self.headers,
                    json={"year": today.year, "month": today.month, "monthly_income": overflow},
                ).status_code,
                400,
                f"PUT /api/monthly-budget should reject {overflow!r} with 400",
            )

        # 6. Combined OnlineOrder price + shipping_cost > MAX_MONEY_VALUE (9999999999.99) must return HTTP 400
        self.assertEqual(
            self.client.post(
                "/api/orders",
                headers=self.headers,
                json={
                    "platform": "Shopee",
                    "store_name": "BigShop",
                    "item_name": "CombinedOverflow",
                    "price": 6000000000,
                    "shipping_cost": 5000000000,
                    "date": today_str,
                },
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.put(
                f"/api/orders/{order_id}",
                headers=self.headers,
                json={"price": 6000000000, "shipping_cost": 5000000000},
            ).status_code,
            400,
        )
        # Ensure existing order was not corrupted by rejected PUT
        unchanged_order = self.client.get("/api/orders", headers=self.headers).get_json()["data"][0]
        self.assertEqual(unchanged_order["price"], 0.1)
        self.assertEqual(unchanged_order["shipping_cost"], 0.2)

    def test_legacy_templates_zero_raw_emojis(self):
        import re
        import unicodedata
        from pathlib import Path

        templates_dir = Path(app_module.__file__).resolve().parent / "templates"
        html_files = sorted(templates_dir.rglob("*.html"))
        self.assertGreater(len(html_files), 0, "Expected legacy Jinja templates under templates/")

        emoji_re = re.compile(
            r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\uFE0E\uFE0F\u200D\u20E3]"
        )
        offenders = []
        for html_file in html_files:
            content = html_file.read_text(encoding="utf-8")
            rel = html_file.relative_to(templates_dir).as_posix()

            # Verify zero raw emoji / pictographic / Symbol-Other characters
            bad_chars = set(emoji_re.findall(content))
            for ch in content:
                if unicodedata.category(ch) == "So":
                    bad_chars.add(ch)
            if bad_chars:
                offenders.append(f"{rel}: {sorted(bad_chars)}")

            # Verify Jinja2 parses every template cleanly
            self.app.jinja_env.parse(content)

        self.assertEqual(offenders, [], f"Found raw emojis/pictographics in legacy templates: {offenders}")


if __name__ == "__main__":
    unittest.main()

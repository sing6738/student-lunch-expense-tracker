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


if __name__ == "__main__":
    unittest.main()

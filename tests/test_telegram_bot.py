import datetime
import os
import tempfile
import unittest
from unittest.mock import patch

import app as app_module
import telegram_bot
from models import Expense, TelegramLink, TelegramLinkCode, User, db, utc_now


class TelegramBotTestCase(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self._orig_db_url = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = f"sqlite:///{self.db_path}"

        self.app = app_module.create_app()
        self.app.config.update(TESTING=True)

        with self.app.app_context():
            user = User(username="tguser", email="tguser@example.com", daily_budget=150.0)
            user.set_password("secret123")
            db.session.add(user)
            db.session.commit()
            self.user_id = user.id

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

    def _send(self, text, chat_id=1001, chat_type="private"):
        replies = []
        with patch.object(telegram_bot, "reply", side_effect=lambda cid, msg: replies.append((cid, msg))):
            with self.app.app_context():
                telegram_bot.handle_message({
                    "chat": {"id": chat_id, "type": chat_type},
                    "text": text,
                })
        return replies

    def test_ignores_group_chat(self):
        replies = self._send("/help", chat_type="group")
        self.assertEqual(replies, [])

    def test_rejects_legacy_password_link(self):
        replies = self._send("/link tguser secret123")
        self.assertEqual(len(replies), 1)
        self.assertIn("ไม่รับรหัสผ่าน", replies[0][1])

    def test_link_with_valid_expired_and_reused_code(self):
        with self.app.app_context():
            db.session.add_all([
                TelegramLinkCode(
                    user_id=self.user_id,
                    code="EXPIRE",
                    expires_at=utc_now() - datetime.timedelta(minutes=1),
                ),
                TelegramLinkCode(
                    user_id=self.user_id,
                    code="ABC234",
                    expires_at=utc_now() + datetime.timedelta(minutes=10),
                ),
            ])
            db.session.commit()

        # Expired code rejected
        expired_reply = self._send("/link EXPIRE")
        self.assertIn("หมดอายุ", expired_reply[0][1])

        # Valid code succeeds (case-insensitive)
        ok_reply = self._send("/link abc234")
        self.assertIn("สำเร็จ", ok_reply[0][1])

        # Reusing the same code fails
        reused_reply = self._send("/link ABC234", chat_id=2002)
        self.assertIn("ไม่ถูกต้องหรือหมดอายุ", reused_reply[0][1])

    def test_log_expense_today_budget_summary_undo_unlink(self):
        with self.app.app_context():
            db.session.add(TelegramLink(user_id=self.user_id, chat_id=1001))
            db.session.commit()

        # Log noodle expense
        r1 = self._send("ก๋วยเตี๋ยวเรือ 55")
        self.assertIn("บันทึก ก๋วยเตี๋ยวเรือ 55.00 บาท", r1[0][1])

        with self.app.app_context():
            exp = Expense.query.filter_by(user_id=self.user_id).first()
            self.assertIsNotNone(exp)
            self.assertEqual(exp.category, "noodle")
            self.assertEqual(exp.price, 55.0)

        # /today, /budget, /summary
        today_r = self._send("/today")
        self.assertIn("55.00", today_r[0][1])

        budget_r = self._send("/budget")
        self.assertIn("150.00", budget_r[0][1])
        self.assertIn("95.00", budget_r[0][1])

        summary_r = self._send("/summary")
        self.assertIn("55.00", summary_r[0][1])

        # /undo deletes latest expense
        undo_r = self._send("/undo")
        self.assertIn("ยกเลิกรายการล่าสุดแล้ว", undo_r[0][1])
        with self.app.app_context():
            self.assertEqual(Expense.query.filter_by(user_id=self.user_id).count(), 0)

        # /unlink disconnects chat
        unlink_r = self._send("/unlink")
        self.assertIn("ยกเลิกการเชื่อมบัญชีแล้ว", unlink_r[0][1])
        after_unlink = self._send("/today")
        self.assertIn("เชื่อมบัญชีก่อน", after_unlink[0][1])

    def test_relink_same_row_and_cross_chat_without_integrity_error(self):
        with self.app.app_context():
            other_user = User(username="tguser2", email="tguser2@example.com", daily_budget=120.0)
            other_user.set_password("secret123")
            db.session.add(other_user)
            db.session.flush()
            other_user_id = other_user.id

            db.session.add_all([
                TelegramLinkCode(
                    user_id=self.user_id,
                    code="LINK01",
                    expires_at=utc_now() + datetime.timedelta(minutes=10),
                ),
                TelegramLinkCode(
                    user_id=self.user_id,
                    code="LINK02",
                    expires_at=utc_now() + datetime.timedelta(minutes=10),
                ),
                TelegramLinkCode(
                    user_id=self.user_id,
                    code="LINK03",
                    expires_at=utc_now() + datetime.timedelta(minutes=10),
                ),
                TelegramLinkCode(
                    user_id=other_user_id,
                    code="LINK04",
                    expires_at=utc_now() + datetime.timedelta(minutes=10),
                ),
            ])
            db.session.commit()

        # Initial link: user 1 <-> chat 1001
        r1 = self._send("/link LINK01", chat_id=1001)
        self.assertIn("สำเร็จ", r1[0][1])

        # Same-row re-link: user 1 <-> chat 1001 again
        r2 = self._send("/link LINK02", chat_id=1001)
        self.assertIn("สำเร็จ", r2[0][1])
        with self.app.app_context():
            links = TelegramLink.query.filter_by(user_id=self.user_id).all()
            self.assertEqual(len(links), 1)
            self.assertEqual(links[0].chat_id, 1001)

        # Cross-chat re-link: user 1 moves from chat 1001 -> chat 2002
        r3 = self._send("/link LINK03", chat_id=2002)
        self.assertIn("สำเร็จ", r3[0][1])
        with self.app.app_context():
            links = TelegramLink.query.filter_by(user_id=self.user_id).all()
            self.assertEqual(len(links), 1)
            self.assertEqual(links[0].chat_id, 2002)
            self.assertIsNone(TelegramLink.query.filter_by(chat_id=1001).first())

        # Cross-user re-link onto an already-linked chat (chat 2002 switches user 1 -> user 2)
        r4 = self._send("/link LINK04", chat_id=2002)
        self.assertIn("สำเร็จ", r4[0][1])
        with self.app.app_context():
            link = TelegramLink.query.filter_by(chat_id=2002).first()
            self.assertIsNotNone(link)
            self.assertEqual(link.user_id, other_user_id)
            self.assertIsNone(TelegramLink.query.filter_by(user_id=self.user_id).first())

    def test_truncates_note_longer_than_200_chars(self):
        with self.app.app_context():
            db.session.add(TelegramLink(user_id=self.user_id, chat_id=3003))
            db.session.commit()

        long_note = "ข้าวกะเพรา" + ("พ" * 240)
        reply_msgs = self._send(f"{long_note} 65", chat_id=3003)
        self.assertIn("บันทึก", reply_msgs[0][1])
        self.assertIn("65.00 บาท", reply_msgs[0][1])

        with self.app.app_context():
            exp = Expense.query.filter_by(user_id=self.user_id).first()
            self.assertIsNotNone(exp)
            self.assertEqual(len(exp.note), 200)
            self.assertEqual(exp.note, long_note[:200])
            self.assertEqual(exp.price, 65.0)

    def test_rejects_amount_exceeding_max_money_value(self):
        with self.app.app_context():
            db.session.add(TelegramLink(user_id=self.user_id, chat_id=4004))
            db.session.commit()

        for raw_amount in ("10000000000", "9" * 30):
            replies = self._send(f"ข้าวผัด {raw_amount}", chat_id=4004)
            self.assertEqual(len(replies), 1)
            self.assertIn("9,999,999,999.99 บาท", replies[0][1])

        with self.app.app_context():
            self.assertEqual(Expense.query.filter_by(user_id=self.user_id).count(), 0)


if __name__ == "__main__":
    unittest.main()

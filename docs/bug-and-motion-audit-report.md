# รายงานการตรวจสอบและแก้ไขบั๊ก, Motion Architecture และ Anti-AI-Slop UX

**โปรเจกต์**: `student-lunch-expense-tracker` (LunchTrack)  
**วันที่จัดทำ**: 29 ธันวาคม 2026 (เวลาไทย `Asia/Bangkok`)  
**อ้างอิง Swarm Board**: Audit ต้นฉบับ `#2` · งานแก้ไข Wave 2 (`#12`–`#20`) · บูรณาการและทดสอบ Wave 3 (`#21`) · แก้ไขรอบ 2 (`#31`–`#36`, `#38`, `#40`) · Carbon อนุมัติรอบ 2 (`#46`)

---

## 1. สรุปภาพรวมการตรวจสอบ (Master Bug List)

บั๊กทั้งหมดที่พบจากการ Audit (`#2`) และแก้ไขครบถ้วนใน Wave 2 (`#12`–`#20`) แบ่งออกเป็น 3 กลุ่มหลัก พร้อมระบุไฟล์ที่แก้ไข ระดับความรุนแรง สาเหตุ และชุดทดสอบป้องกันการเกิดซ้ำ (Regression Tests)

### 1.1 Backend, API, Telegram Bot และ Legacy Flask (`WF-02` / `#18`)

| # | ความรุนแรง | ไฟล์และบรรทัดที่แก้ไข | สาเหตุ / ปัญหาเดิม | แนวทางแก้ไข | การทดสอบป้องกันซ้ำ |
|---|:---:|---|---|---|---|
| 1 | **High** | `models.py:149`, `api.py:555-668`, `api.py:685-817`, `api.py:1188,1209` | ร้านอาหารของระบบ (`"สั่งของออนไลน์"`, `"Telegram Bot"`) โผล่ใน `GET /api/restaurants` และ Insights และเปิดให้สร้าง/แก้ไข/ลบร้านและเมนูระบบได้ | เพิ่ม `SYSTEM_RESTAURANT_NAMES` ใน `models.py` กรองออกจาก `GET /api/restaurants` และ `/api/analytics/insights` พร้อมกันการ `POST`/`PUT`/`DELETE` ร้าน/เมนูระบบ (ตอบ HTTP `403` ข้อความไทย) | `tests/test_api.py` (`test_system_restaurants_hidden_and_guarded`) |
| 2 | **High** | `models.py:233-235`, `api.py:1584-1595` | `MonthlyBudget.remaining_for_variable` clamp ค่าติดลบเป็น `0` ทำให้ `/api/monthly-budget/summary` ซ่อนยอดขาดดุลเมื่อรายจ่ายคงที่สูงกว่ารายรับ | คำนวณ `net_after_fixed = round(income - total_fixed, 2)` และ `remaining_balance = round(net_after_fixed - spent, 2)` โดยยังรักษา `remaining_for_variable` เพื่อความเข้ากันได้ย้อนหลัง | `tests/test_api.py` (`test_monthly_budget_deficit_exact_negative_values`) |
| 3 | **High** | `api.py:1281-1282`, `api.py:1325-1348`, `api.py:1414-1423` | `POST`/`PUT /api/orders` รับเฉพาะ `date` ไม่รับ `order_date` ทั้งที่ `GET /api/orders` คืน `order_date` และปล่อยสตริงว่างผ่านเป็นวันนี้ | รับทั้ง `date` และ `order_date` ปฏิเสธสตริงว่างด้วย `400` และคืนทั้ง `order_date` และ `date` พร้อมกันใน `GET /api/orders` | `tests/test_api.py` (`test_orders_date_parity_and_validation_limits`) |
| 4 | **High** | `api.py:152-166`, `api.py:462,508-521`, `api.py:1297-1311`, `api.py:1384-1433`, `api.py:1536` | ขาดการตรวจความยาว VARCHAR ให้ตรงกับ `models.py` และการเช็ก `username`/`email` แยกตัวพิมพ์เล็กใหญ่ | เพิ่ม `_parse_text` ตรวจความยาว (`username` 3–80, `email` <= 120 + format, `platform` <= 50, `store_name`/`item_name`/`tracking_number`/`restaurant`/`menu`/`wishlist_name` <= 100, `note`/`fixed_other_note` <= 200) และใช้ `func.lower` ใน auth/profile/restaurant/menu | `tests/test_api.py` (`test_orders_date_parity_and_validation_limits`, `test_register_validation_and_normalization`) |
| 5 | **Med** | `api.py:169-188`, `api.py:200-210` | `_parse_float` และ `int(...)` ไม่ปฏิเสธ `bool` (`True`/`False` ถูกแปลงเป็น `1`/`0`) | เพิ่ม `_parse_int` และตรวจ `isinstance(value, bool)` ใน `_parse_float` และ JWT `user_id` | `tests/test_api.py` (`test_orders_date_parity_and_validation_limits`) |
| 6 | **Med** | `api.py:63-75`, `api.py:255-265`, `api.py:1321,1410` | สถานะคำสั่งซื้อหรือหมวดหมู่ที่ไม่รู้จักถูก coerce เป็น `'ordered'` / `'other'` แบบเงียบ ๆ | บังคับตรวจผ่าน `ORDER_STATUS_MAP` และ `LEGACY_TO_CANONICAL_CATEGORY` คืน HTTP `400` เมื่อส่งค่าไม่ถูกต้อง | `tests/test_api.py` (`test_orders_date_parity_and_validation_limits`) |
| 7 | **Med** | `api.py:41,979-980` | `POST /api/expenses/batch` ไม่จำกัดจำนวนรายการต่อคำขอ | เพิ่ม `MAX_BATCH_SIZE = 50` | Inline smoke test (`#18`) |
| 8 | **Med** | `api.py:838,942,1268`, `app.py:843,883` | ขาด `Expense.id.desc()` / `OnlineOrder.id.desc()` tie-breaker ทำให้ pagination แกว่งเมื่อสร้าง batch พร้อมกัน | เพิ่ม `id.desc()` เป็นลำดับรองใน API และ Legacy queries | Code audit (`#18`) |
| 9 | **Med** | `api.py:1064-1068` | `/api/analytics/summary` `spent_month` ไม่มีเงื่อนไข `expense_date <= today` ทำให้รายการอนาคตดันยอดเดือนนี้สูงเกินจริง | จำกัดขอบบน `Expense.expense_date <= today` (อิงเวลาไทย `bangkok_today()`) | `tests/test_api.py` (`test_analytics_summary_excludes_future_and_export_bangkok_thai`) |
| 10 | **Med** | `api.py:1170-1240` | `/api/analytics/insights` ไม่สนใจ `?year=&month=` สำหรับยอดเปรียบเทียบ MoM และรวมร้านระบบ | รองรับ `?year=&month=` ใน `current_month_total`/`previous_month_total`/`mom_change_percent` และกรอง `SYSTEM_RESTAURANT_NAMES` | `tests/test_api.py` (`test_system_restaurants_hidden_and_guarded`) |
| 11 | **Low** | `api.py:46-54`, `api.py:951-965` | `/api/expenses/export` ใช้ชื่อไฟล์คงที่ `expenses.csv` และส่งค่าหมวดหมู่ภาษาอังกฤษดิบ | ใช้ `expenses-<bangkok_today>.csv` และแมปหมวดหมู่เป็นภาษาไทยผ่าน `CSV_CATEGORY_LABELS` พร้อม `_sanitize_csv_cell` | `tests/test_api.py` (`test_analytics_summary_excludes_future_and_export_bangkok_thai`) |
| 12 | **Low** | `api.py:98-115` และ commit handlers | บาง endpoint ไม่มี `rollback()` เมื่อ commit พลาด และ `_rate_limit_auth` ไม่ลบ bucket เก่า | ครอบ `db.session.commit()` ด้วย `try/except: db.session.rollback()` และเพิ่ม stale-key eviction ใน `_rate_limit_auth` | `tests/test_api.py` (`test_auth_rate_limit_and_production_csp`) |
| 13 | **High** | `telegram_bot.py:98-117` | `_link_with_code` ลบแถวเก่าแล้ว insert ใหม่โดยไม่ `flush()` ทำให้ติด UNIQUE `IntegrityError` และเสี่ยง double-delete เมื่อ `existing.id == old_link.id` | กัน double-delete และเรียก `db.session.flush()` ก่อน `db.session.add(TelegramLink(...))` | `tests/test_telegram_bot.py` (`test_relink_same_row_and_cross_chat_without_integrity_error`) |
| 14 | **Med** | `telegram_bot.py:215-219`, `telegram_bot.py:247-258` | `note` ไม่ตัดที่ 200 ตัวอักษร (เสี่ยงพังบน PostgreSQL) และ polling loop ไม่มี `rollback()`/ดัก JSON+DB errors | ตัด `note.strip()[:200]` เช็ก `math.isfinite(amount)` แยก error รายข้อความพร้อม `db.session.rollback()` | `tests/test_telegram_bot.py` (`test_truncates_note_longer_than_200_chars`) |
| 15 | **High** | `app.py:51-55`, `app.py:889-896` | Legacy `/legacy/history/export` ไม่ sanitize CSV formula injection | เพิ่ม `_sanitize_csv_cell` ป้องกัน `=`, `+`, `-`, `@`, `\t`, `\r` | `tests/test_api.py` (`test_legacy_history_export_sanitizes_csv_and_api_404_is_json`) |
| 16 | **Med** | `app.py:200-219` | Flask 404/500/CSRF handlers คืน HTML แม้เป็นเส้นทาง `/api/*` | ตรวจ `request.path.startswith("/api/")` เพื่อคืน JSON error response ที่สอดคล้องกับ API | `tests/test_api.py` (`test_legacy_history_export_sanitizes_csv_and_api_404_is_json`) |
| 17 | **Med** | `app.py:268-307`, `app.py:772,850,1350`, legacy routes | `_menu_cache["restaurants"]` แคช ORM detached objects, `/monthly-budget` ไม่ validate year/month, `add_menu`/`edit_menu`/dashboard POST แปลงราคาผิดเป็น `0.0` หรือรีเซ็ตงบว่างเป็น `100.0`, `update_order_status` ไม่ sync ราคา/วันที่ | เปลี่ยนแคชเป็น plain dicts (กรองร้านระบบออก), validate `year`/`month`, เช็ก `math.isfinite`, ป้องกันแก้ร้านระบบ และ sync `price`/`expense_date` ใน `update_order_status` | Inline smoke test (`#18`) |

### 1.2 Auth, Offline Sync และ Timezone `Asia/Bangkok` (`WF-03` / `#19`, `WF-04` / `#14`)

| # | ความรุนแรง | ไฟล์และบรรทัดที่แก้ไข | สาเหตุ / ปัญหาเดิม | แนวทางแก้ไข | การทดสอบป้องกันซ้ำ |
|---|:---:|---|---|---|---|
| 18 | **High** | `frontend/src/api/client.ts:16-30,68` | `getTokenExpirySeconds` ไม่เติม padding `=` ก่อน `atob()` ทำให้ proactive JWT refresh พัง ~2/3 ของเคส | เติม base64url `=` padding ก่อน decode พร้อม guard ป้องกันเซสชันถูกสลับระหว่าง refresh | Smoke verification (`#19`) |
| 19 | **High** | `frontend/vite.config.ts:113-124` | Workbox cache `/api/*` ทั้งหมดรวม `/api/auth/*`, `/api/profile`, `/api/expenses/export` และ opaque status `0` | จำกัด `urlPattern: /^\/api\/(?!auth\/|profile|expenses\/export).*/i`, `networkTimeoutSeconds: 4`, และ `statuses: [200]` เท่านั้น | `frontend/tests/motion.test.ts` (Workbox exclusion test) |
| 20 | **High** | `frontend/src/stores/auth.ts:48-130` | `clearAuth()`/`logout()` ล้างแค่ token ทำให้ state และ cache รั่วข้ามผู้ใช้บนอุปกรณ์ที่ใช้ร่วมกัน | เพิ่ม `resetState()` ในทั้ง 6 stores, ล้าง `localStorage['lunch_roulette_prefs']` และลบ Workbox `'api-cache'` เมื่อ logout หรือสลับ `user.id` | Code audit (`#19`) |
| 21 | **Med** | `frontend/src/api/client.ts:85-105` | 401 interceptor ล้าง auth และ redirect ซ้ำแม้เป็น 401 จาก `/auth/login` | ข้าม redirect สำหรับ `/auth/login` และ `/auth/register` พร้อม `isRedirectingToLogin` deduplication | Code audit (`#19`) |
| 22 | **High** | `frontend/src/composables/useOffline.ts:35,81-118`, `frontend/src/components/common/AppHeader.vue`, `frontend/src/App.vue` | ไม่มี mutex ทำให้ `App.vue` และ `AppHeader.vue` แข่งกัน sync และ double-POST; poison-pill (`400`/`404`/`422`) ค้างคิวถาวร; IndexedDB ไม่แยก `userId` | เพิ่ม module-level `inFlightSync` mutex, ย้าย auto-sync ให้ `App.vue` เป็นเจ้าของเดียว (watch `isAuthenticated`), อัปเกรด Dexie `version(2)` แยก `userId`, และทิ้งรายการ poison-pill (`400`/`404`/`422`) พร้อมรายงาน `{ synced, remaining, dropped }` | Code audit (`#19`, `#14`) |
| 23 | **Med** | `frontend/src/stores/expenses.ts:23-24,85-174` | `addExpensesBatch` ไม่มี offline fallback, `deleteExpense` ไม่อัปเดต `meta.total`, และขาด sequence race guard ใน stores | เพิ่ม `isSyncing`, `lastBatchSavedOffline`, offline fallback ใน batch, sequence counters ใน `expenses`/`budget`/`monthlyBudget`/`analytics`/`orders`/`restaurants`, และแจ้ง refresh `budgetStore` หลัง sync | Code audit (`#19`) |
| 24 | **High** | `frontend/src/utils/date.ts:1-112`, `frontend/src/composables/useFormat.ts` | ใช้ `toISOString().split('T')[0]` และ parse `YYYY-MM-DD` แบบ UTC/local TZ ทำให้เวลา 00:00–06:59 น. ในไทยย้อนกลับไปเมื่อวาน | เพิ่ม `getBangkokTodayStr`, `getBangkokYearMonth`, `getBangkokHour` ผ่าน `Intl.DateTimeFormat(..., { timeZone: 'Asia/Bangkok' })`, parse plain `YYYY-MM-DD` ที่ `05:00 UTC` (เที่ยงวันไทย), และ format ด้วย `th-TH-u-ca-buddhist` | `frontend/tests/date.test.ts` (5/5 tests) |

### 1.3 UI/UX Flows, Forms, Navigation และ Accessibility (`WF-04`..`WF-10` / `#12`–`#17`, `#20`)

| # | ความรุนแรง | ไฟล์และบรรทัดที่แก้ไข | สาเหตุ / ปัญหาเดิม | แนวทางแก้ไข | การทดสอบป้องกันซ้ำ |
|---|:---:|---|---|---|---|
| 25 | **High** | `frontend/src/components/common/MobileNavBar.vue:61-83,161-171` | `contain: layout paint` บน `.mobile-nav-bar` ตัดครึ่งบนของ `.nav-fab` (`margin-top: -20px`) | ย้าย `backdrop-filter: blur(8px)`, `transform: translateZ(0)`, และ `contain: layout paint` ไปไว้ใน `.mobile-nav-backdrop` แทน | `frontend/tests/motion.test.ts` (PostCSS block check) |
| 26 | **Med** | `frontend/src/styles/main.css:453-476` | `.page-transition-*` ใช้ `filter: blur(...)` และ `scale(...)` ซึ่งกิน GPU บนเดสก์ท็อปและรบกวน `position: fixed` | เปลี่ยนเป็น GPU-only `opacity` + `translate3d(0, 8px, 0)` / `translate3d(0, -4px, 0)` | `frontend/tests/motion.test.ts` (PostCSS `.page-transition-*` check) |
| 27 | **Low** | `frontend/src/components/common/AppHeader.vue`, `AppFooter.vue`, `EmptyState.vue`, `LoadingSpinner.vue`, `router/index.ts` | Dead `.sheet-fade-*` CSS, ปี `2026` hardcoded, ขาด `role="dialog" aria-modal="true"`, สี spinner หลายสี | ล้าง dead CSS, ใช้ `new Date().getFullYear()`, เพิ่ม ARIA dialog/menu และ touch target >= 44px, ปรับ spinner เป็นสี Deep Forest และรองรับ `prefers-reduced-motion` ใน `scrollBehavior` | `frontend/tests/motion.test.ts` |
| 28 | **High** | `frontend/src/views/DashboardView.vue:191-324` | Quick Reorder รั่วร้านระบบ/ออนไลน์และดึงแค่ 6 รายการล่าสุด, greeting ใช้เวลาเครื่องผู้ใช้, `handleQuickSetBudget` ดึง summary ซ้ำ, sync ไม่มี toast | ดึง 20 รายการ (แสดง 6 ล่าสุด) เรียง Quick Reorder ตามความถี่และกรอง `SYSTEM_RESTAURANT_NAMES` + `'online'`, ใช้ `getBangkokHour()`/`formatDateTH()`, เพิ่ม toast รายงานผล sync, ลบ double-fetch และเพิ่ม retry สำหรับ analytics | `vue-tsc` + build check |
| 29 | **High** | `frontend/src/components/expense/ExpenseForm.vue:19,74,193-295`, `AddExpenseView.vue`, `AddMultiExpenseView.vue`, `EditExpenseView.vue` | คำนวณงบคงเหลือหักซ้ำตอนแก้ไขและหักจากงบวันนี้แม้วันที่ไมใช่วันนี้, ไม่ส่ง `isSubmitting` ทำให้กดซ้ำได้, `EditExpenseView` ไม่กัน ID ไม่ถูกต้อง (`/api/expenses/NaN`), race condition ตอนโหลดเมนู | เพิ่ม `isSubmitting` double-submit guard, คำนวณ projection เฉพาะเมื่อ `date === getBangkokTodayStr()` (บวกคืนยอดเดิมตอนแก้), เพิ่ม `menuFetchSeq` guard, reactive `expenseId` guard, `:inert="!showExtraDetails"`, offline batch toast, `maxlength="200"` และ `normalizeCategory` | `vue-tsc` + build check |
| 30 | **Med** | `frontend/src/views/HistoryView.vue:41,152,209,285`, `ExpenseFilters.vue`, `ExpenseList.vue`, `ExpenseCard.vue` | ลบแถวแล้ว pagination เพี้ยน, DataTable `sortable` เรียงแค่หน้าปัจจุบัน, CSV filename ใช้ UTC, Blob error แสดงข้อความดิบ, แผง filter พับแล้วยัง tab เข้าได้ | Reload/ลดหน้าเมื่อแถวสุดท้ายของหน้า `> 1` ถูกลบ, ลบ `sortable` ชวนเข้าใจผิด, ใช้ `formatDateInput(new Date())`, parse JSON Blob error, เพิ่ม `:inert="!showFilters"`, validate `date_from <= date_to` พร้อมปุ่มสลับวันที่ | `vue-tsc` + build check |
| 31 | **High** | `frontend/src/views/LunchRouletteView.vue:14,77,754-764`, `ManageMenusView.vue:19,52-60`, `OnlineOrdersView.vue:44,275-291,489-509` | Roulette ค้างค่า `localStorage` ร้านเก่า/ขาด `category` query/ข้อความว่างผิดสาเหตุ, ManageMenus ยอมรับราคา `<= 0`/ปุ่มเล็ก `< 44px`, OnlineOrders กดซ้ำได้/ไม่ refresh budget/กลืน clipboard error | กรองร้านระบบเชิงป้องกัน, รีเซ็ต stale `selectedRestaurantId`, ส่ง `category` query, Focus trap + scroll lock ใน modal, บังคับราคาเมนู `> 0`, เพิ่ม `saving` + `updatingOrderId` locks, refresh `budgetStore` ทุก mutation, แจ้ง toast เมื่อคัดลอกเลขพัสดุไม่ได้ | `vue-tsc` + build check |
| 32 | **Med** | `frontend/src/views/MonthlyBudgetSummaryView.vue:81,136,234-247`, `MonthlyBudgetView.vue:136`, `AnalyticsView.vue`, `BudgetView.vue`, `CalendarHeatmap.vue`, `ExpenseChart.vue`, `CategoryChart.vue` | `variableUsedPercent` คืน `0%` เมื่อรายจ่ายคงที่เกินรายรับ, ลิงก์ไปมาระหว่างตั้งค่า/สรุปทำเดือนหาย, heatmap อิง TZ เครื่อง, `.stats-row` แน่นบนจอ 320px, empty chart hardcoded | แก้ `variableUsedPercent = 100` เมื่อขาดดุล + แบนเนอร์แจ้งยอดขาดดุล, ซิงค์ `?year=&month=` ผ่าน `router.replace`, อิง heatmap กับ `getBangkokTodayStr()`, ปรับ `.stats-row` responsive, ใช้ `rangeLabel` และ `role="tab"` / `role="gridcell"` | `vue-tsc` + build check |
| 33 | **Low** | `frontend/src/views/LoginView.vue:23,52`, `RegisterView.vue`, `ProfileView.vue:36,50,147`, `NotFoundView.vue` | `LoginView` ไม่ sanitize `redirect`, `ProfileView` แปลง `dailyBudget` ว่างหรือ `wishlistPrice === 0` เป็นค่าผิด, ไม่มี countdown รหัส Telegram | เพิ่ม `getSafeRedirect` กัน open redirect, คง `dailyBudget` nullable และ `wishlistPrice === 0`, เพิ่ม `maxlength` ครบ, countdown `mm:ss` อิง `Asia/Bangkok` + copy morph, refresh `budgetStore` หลังบันทึก | `vue-tsc` + build check |

---

## 2. Motion Architecture & Smoothness Upgrades

- **GPU-Composited Only**: ห้ามใช้ `transition: all` หรือ transition บน `width`, `height`, `top`, `left`, `right`, `bottom` ทั่วทั้ง `frontend/src/**/*.{vue,css}` (ตรวจสอบอัตโนมัติใน `motion.test.ts`).
- **Progress Bars ทั้ง 4 จุด** (`DashboardView.vue`, `LunchRouletteView.vue`, `MonthlyBudgetSummaryView.vue`, `BudgetProgress.vue`): ใช้ `transform: translate3d(...)`, `transition: transform`, และ `will-change: transform` ทั้งใน source และ compiled JS chunks.
- **Unclipped Mobile Navigation FAB**: แยก `.mobile-nav-backdrop` ออกมาถือ `backdrop-filter: blur(8px)`, `transform: translateZ(0)`, และ `contain: layout paint` ในขณะที่ `.mobile-nav-bar` ปล่อยว่างไม่ clip `.nav-fab` (`margin-top: -20px`).
- **Refined Easing Tokens (`frontend/src/styles/main.css:62-65`)**:
  - `--ease-out-expo: cubic-bezier(0.16, 1, 0.3, 1)` สำหรับการเลื่อนและการเปิดตัวแผง
  - `--ease-spring: cubic-bezier(0.22, 1.18, 0.36, 1)` สำหรับ tactile bounce ของปุ่ม FAB, active tab pill และ chip checkmark
  - `--ease-out-quart` / `.shake-error` (`@keyframes gentleShake` ด้วย `translate3d`) สำหรับ validation feedback
- **Smooth Page Transitions & Scroll Sync**: `.page-transition-*` ใช้เฉพาะ `opacity` + `translate3d` ไม่มี `filter: blur(` และสอดคล้องกับ `router/index.ts` `scrollBehavior` (`savedPosition`, `behavior: 'instant'`).
- **Living Numbers & Dynamic Lists**: ใช้ `useAnimatedNumber` บน KPI หลัก (Dashboard, History, Analytics, Budget, MonthlyBudget, ManageMenus, OnlineOrders) และ `<TransitionGroup name="list-motion">` บนรายการอาหาร/Quick Reorder/Active Filter Chips/Menu Rows/Orders.
- **Mobile & Accessibility First**:
  - PostCSS plugin `hoverOnlyOnPointerDevices()` ใน `frontend/vite.config.ts:42-66` ครอบทุก `:hover` rule ใน production CSS ด้วย `@media (hover: hover) and (pointer: fine)` (ตรวจพบ **71 guarded rules / 0 unguarded**).
  - รองรับ `min-height: 100dvh`, `touch-action: manipulation`, `scrollbar-gutter: stable`, touch targets >= 44px และ `@media (prefers-reduced-motion: reduce)`.

---

## 3. Anti-AI-Slop UX Upgrades

- **Editorial Palette & Typography**: โทน Warm Alabaster (`#F7F6F2`), Deep Forest (`#163E32`), Mango (`#C28424`), และ Coral (`#C8322B`) ใช้ `Plus Jakarta Sans` + `Noto Sans Thai`, `tabular-nums` บนตัวเลขการเงินทุกจุด และ `letter-spacing: 0` บนหัวข้อภาษาไทยเพื่อรักษาวรรณยุกต์.
- **Zero Raw Emojis in SPA**: สแกน `frontend/src/**/*.vue` ยืนยัน **0 emojis** ใช้ SVG icons (`CategoryIcon.vue`) และ PrimeIcons เท่านั้น (ป้องกันการถดถอยด้วย test ใน `frontend/tests/motion.test.ts`).
- **Editorial Headers แทน Boxed Icon Squares**: ถอดกรอบไอคอนสี่เหลี่ยมซ้ำซากออกและแทนด้วย `.editorial-eyebrow` + หัวข้อหลักชัดเจนใน Analytics, Budget, MonthlyBudget, History, LunchRoulette, ManageMenus, OnlineOrders และหน้า Auth/404.
- **Forest-Sage Calendar Heatmap (`CalendarHeatmap.vue:210,378`)**: เปลี่ยนสเกลสีเขียว Tailwind neon เดิมเป็น Forest-Sage 5 ระดับกลมกลืน (`#F7F6F2` → `#E7F0EC` → `#BDD6CB` → `#4E856E` → `#163E32`) พร้อมไฮไลต์วันนี้สี Mango.
- **Dismissible Active Filter Chips (`HistoryView.vue:285-286`, `main.css:399`)**: แสดงตัวกรองที่ใช้งานอยู่เป็น chip กดปิดทีละตัวหรือล้างทั้งหมดได้ใน 1 คลิก.
- **Canteen Meal Ticket (`LunchRouletteView.vue:754-764,1429`)**: ปรับการ์ดผลลัพธ์การสุ่มเป็น **“ตั๋วมื้อกลางวัน”** สไตล์ใบเสร็จโรงอาหาร พร้อมรอยปรุ วงกลมเว้าข้างตั๋ว หมายเลข `NO.` และแถบประเมินความพอดีงบ.
- **Month Query-Param Continuity**: หน้า `MonthlyBudgetView.vue` และ `MonthlyBudgetSummaryView.vue` ส่งต่อ `?year=&month=` ข้ามกันและรองรับ Back/Forward ของเบราว์เซอร์โดยไม่หลุดกลับเดือนปัจจุบัน.
- **Segmented Controls**: ปรับตัวเลือกช่วงเวลา Analytics และแท็บสถานะ OnlineOrders ให้ใช้ `.segmented-control` / `.segmented-btn` พร้อม `role="tab"` และ `:aria-selected`.
- **Grounded Thai Copy**: แทนข้อความ generic (`"บันทึกง่าย รวดเร็วในไม่กี่วินาที"`, `"ง่ายๆ"`) ด้วยข้อความเฉพาะบริบทโรงอาหารนักเรียน.

---

## 4. การแก้ไขรอบที่ 2 ตามผลการรีวิวจาก Carbon (`#24` → `#31`–`#36`, `#38`)

หลังการรีวิวรอบแรกโดย `wf12-carbon-reviewer` (`#24`, `gemini-4-carbon-high`) พบข้อบกพร่องจริง 6 รายการ (3 High, 2 Med, 1 Low) และแก้ไขครบถ้วนทุกรายการแล้วใน Working Tree:

| # | ความรุนแรง | Owner | ไฟล์และบรรทัดที่แก้ไข | สาเหตุเดิม | การแก้ไข | Regression Test |
|---|:---:|---|---|---|---|---|
| C1 | **High** | `WF-08` (`#33`) | `frontend/src/views/HistoryView.vue:381-382`, `frontend/src/components/expense/ExpenseList.vue:24-28,53-54`, `frontend/src/components/expense/ExpenseCard.vue:19-22,28-34` | `HistoryView` ส่ง `:on-edit`/`:on-delete` ขณะที่ `ExpenseList` bind ทั้ง `:on-edit` และ `@edit` ทำให้ Vue 3 `initProps` ทับ handler จนปุ่มแก้ไข/ลบในมือถือไม่ทำงาน | เปลี่ยนเป็น `@edit="handleEdit"` และ `@delete="handleDelete"` ลบ prop `onEdit`/`onDelete` ที่ชนกัน และส่งต่อผ่าน `emit('edit'...)`/`emit('delete'...)` | `frontend/tests/motion.test.ts` (emit wiring invariant) |
| C2 | **High** | `WF-03` (`#36`) + `WF-04` (`#31`, `#38`) | `frontend/src/api/client.ts:30`, `frontend/src/stores/expenses.ts:30-41,84,101,165`, `frontend/src/composables/useOffline.ts:121-138`, `frontend/src/App.vue:9,25` | Reload/offline-boot deadlock เมื่อ `user === null` แต่มี token, toast `"ซิงค์ได้บางส่วน"` รั่วหน้า `/login`, และการเขียน `userId: null` ข้ามผู้ใช้ | Export `getTokenUserId(token)` จาก JWT, เพิ่ม `resolveActiveUserId()`, auto-`fetchMe()` ใน `syncQueue()`, รองรับ `{ getUserId }` ใน `useOffline` (wired ใน `App.vue`) และ watch `[isAuthenticated, user?.id]` | `vue-tsc` + build + code audit (`#36`, `#38`) |
| C3 | **High** | `WF-02` (`#34`) + `WF-07` (`#35`) + `WF-09` (`#32`) | `api.py:1023`, `frontend/src/components/expense/ExpenseForm.vue:240-261,521-548`, `frontend/src/views/AddMultiExpenseView.vue:133-141,187-192,384-411`, `frontend/src/views/AddExpenseView.vue:51,79-146,203-226`, `frontend/src/views/BudgetView.vue:80` | `GET /api/budget` ส่ง `is_over_budget: True` เมื่อไม่ได้ตั้งงบ (`None`/`0`) และ UI แสดงงบปลอม `฿0` / `-฿50` สีแดง (และสับสนระหว่าง offline กับ unset) | แก้ `api.py` ให้ `is_over_budget` เป็น `False` เมื่อ `daily_budget` ไม่ตั้ง/เป็น `0` และแยกสถานะ `unavailable` (`summary === null`), `unset` (`daily_budget <= 0`), `configured` ข้ามฟอร์ม/modal/BudgetView | `tests/test_api.py` (`test_budget_and_monthly_budget_validation`) |
| C4 | **Med** | `WF-03` (`#36`) | `frontend/vite.config.ts:113` | Workbox 7.4 `RegExpRoute` ทดสอบกับ `url.href` แต่ pattern เดิมขึ้นต้นด้วย `^\/api\/` ทำให้ไม่ cache API จริงในเบราว์เซอร์ | เปลี่ยนเป็น `urlPattern: /(?:^|\/\/[^/]+)\/api\/(?!auth\/|profile|expenses\/export).*/i` เพื่อ match same-origin `https://host/api/...` และกัน cross-origin/auth/profile/export | `frontend/tests/motion.test.ts` (Workbox 7.4 `RegExpRoute` simulation) |
| C5 | **Med** | `WF-08` (`#33`) + `WF-03` (`#36`) | `frontend/src/components/expense/ExpenseFilters.vue:40-106`, `frontend/src/utils/date.ts:3,37,94-105` | PrimeVue `DatePicker` เลื่อนวันย้อนหลังนอกเขตเวลา `Asia/Bangkok` และ `formatDateInput` ตัด 10 ตัวแรกจาก ISO UTC string โดยไม่แปลงเป็นเวลาไทย | ใช้ local calendar helpers (`formatLocalCalendarDate`/`parseLocalCalendarDate`) ใน `ExpenseFilters.vue` และให้ `formatDateInput` ใช้ `PLAIN_YMD_RE` แล้วแปลง ISO timestamp เป็น `Asia/Bangkok` | `frontend/tests/date.test.ts` (`'2026-12-28T18:30:00Z'` → `'2026-12-29'`, `'2026-02-31'` → `''`) |
| C6 | **Low** | `WF-03` (`#36`) | `frontend/src/utils/constants.ts:19` | สี Tailwind Violet `#7C3AED` ยังตกค้างใน `CATEGORY_COLORS.online` (โผล่ใน History/Analytics) | เปลี่ยนเป็น Editorial Warm Mango/Amber `'#8C5B10'` | `frontend/tests/motion.test.ts` (zero violet/purple hex scan) |

---

## 5. สรุป Workflow ทั้ง 12 ชุด (`WF-01`..`WF-12`)

| Workflow | Agent | ขอบเขตงานหลัก | สถานะ |
|---|---|---|:---:|
| **WF-01** | `wf01-audit-env` | ติดตั้ง deps, baseline checks, Master Bug List (`#2`) | เสร็จสิ้น |
| **WF-02** | `wf02-backend-api` | `models.py`, `api.py`, `telegram_bot.py`, `app.py` (`#18` + R2 `#34`) | เสร็จสิ้น |
| **WF-03** | `wf03-core-offline-auth` | `vite.config.ts`, `date.ts`, `constants.ts`, `useOffline.ts`, `api/client.ts`, `stores/**`, `types/**` (`#19` + R2 `#36`) | เสร็จสิ้น |
| **WF-04** | `wf04-design-motion-shell` | `main.css`, `App.vue`, `router/index.ts`, `MobileNavBar.vue`, `AppHeader.vue`, `AppFooter.vue`, `EmptyState.vue`, `LoadingSpinner.vue` (`#14` + R2 `#31`, `#38`) | เสร็จสิ้น |
| **WF-05** | `wf05-auth-profile` | `LoginView.vue`, `RegisterView.vue`, `ProfileView.vue`, `NotFoundView.vue` (`#12`) | เสร็จสิ้น |
| **WF-06** | `wf06-dashboard-today` | `DashboardView.vue` (`#16`) | เสร็จสิ้น |
| **WF-07** | `wf07-expense-capture` | `ExpenseForm.vue`, `RestaurantSelector.vue`, `MenuSelector.vue`, `AddExpenseView.vue`, `AddMultiExpenseView.vue`, `EditExpenseView.vue` (`#17` + R2 `#35`) | เสร็จสิ้น |
| **WF-08** | `wf08-history-ledger` | `HistoryView.vue`, `ExpenseList.vue`, `ExpenseCard.vue`, `ExpenseFilters.vue` (`#13` + R2 `#33`) | เสร็จสิ้น |
| **WF-09** | `wf09-analytics-budget` | `AnalyticsView.vue`, `ExpenseChart.vue`, `CategoryChart.vue`, `CalendarHeatmap.vue`, `BudgetView.vue`, `BudgetProgress.vue`, `BudgetSettings.vue`, `MonthlyBudgetView.vue`, `MonthlyBudgetSummaryView.vue` (`#15` + R2 `#32`) | เสร็จสิ้น |
| **WF-10** | `wf10-roulette-orders` | `LunchRouletteView.vue`, `ManageMenusView.vue`, `OnlineOrdersView.vue` (`#20`) | เสร็จสิ้น |
| **WF-11** | `wf11-integration-tests` | Regression tests (Backend/Telegram/Frontend), production build (`static/**`), รายงานฉบับนี้ (`#21` + R2 `#39`) | เสร็จสิ้น |
| **WF-12** | `wf12-carbon-reviewer` | ตรวจทานรอบที่ 1 (`#24` changes requested → แก้ครบทั้ง 6 จุดแล้ว) และรอบที่ 2 | เสร็จสิ้น — **อนุมัติแล้ว** (`#46`, `gemini-4-carbon-high`) |

---

## 6. ผลการทดสอบและ Production Build (WF-11 Round-2 Verification)

| รายการตรวจ | คำสั่ง | Baseline (`WF-01`) | รอบ 1 (`WF-11`) | ผลล่าสุด (`WF-11` R2) | สถานะ |
|---|---|---|---:|---:|:---:|
| Python Syntax | `python3 -m py_compile app.py api.py models.py forms.py config.py telegram_bot.py` | — | exit `0` | exit `0` | ผ่าน |
| Python Unit & Regression Tests | `python3 -m unittest discover -s tests -v` | 18/18 OK (15.314s) | 25/25 OK (19.777s) | **25/25 OK** (18.857s) — `test_api.py`: 19, `test_telegram_bot.py`: 6 | ผ่าน |
| PrimeVue MIT License Check | `node scripts/verify-prime-mit.mjs` (ใน `npm run build`) | 9 packages verified | 9 packages verified | **9 packages verified** | ผ่าน |
| TypeScript & Vue Typecheck | `vue-tsc -b` (ใน `npm run build`) | exit `0` | exit `0` | exit `0` | ผ่าน |
| Vite Production Build + PWA | `vite build` (ใน `frontend/`) | 532 modules, 76 entries (2082.99 KiB) | 532 modules (1.29s), 71 entries (2159.37 KiB) | **built in 1.16s**, precache **71 entries (2162.20 KiB)** | ผ่าน |
| Frontend Unit & Motion Invariant Tests | `cd frontend && npm test` | 11/11 pass (2 suites) | 21/21 pass (3 suites) | **23/23 pass, 0 fail** (3 suites, 233.00ms) — `constants`: 6, `date`: 5, `motion`: 12 | ผ่าน |
| Production CSS `:hover` AST Guard | `motion.test.ts` (PostCSS) | — | 71 guarded, 0 unguarded | **71 guarded rules, 0 unguarded** | ผ่าน |
| Zero Raw Emoji Scan (`frontend/src/**/*.vue`) | `motion.test.ts` | 0 hits | 0 hits | **0 hits** | ผ่าน |
| Zero Violet/Purple/Indigo/Fuchsia Hex (`frontend/src/**`) | `motion.test.ts` | — | — | **0 hits** | ผ่าน |
| Workbox 7.4 `RegExpRoute` Full-URL Simulation | `motion.test.ts` | — | — | **5 cache / 8 skip passed** | ผ่าน |
| `HistoryView` → `ExpenseList` → `ExpenseCard` Emit Wiring | `motion.test.ts` | — | — | **Passed (zero colliding props)** | ผ่าน |

### รายละเอียด Production Bundle หลัก (`../static/assets`)
- `index-j_a_Im2d.js`: `602.81 kB` (`gzip: 163.56 kB`) — *มีคำเตือน > 500 kB*
- `HistoryView-yksccxmv.js`: `388.89 kB` (`gzip: 80.60 kB`)
- `AnalyticsView-MqCa5wz5.js`: `209.92 kB` (`gzip: 72.35 kB`)
- `select-BkXN1rXd.js`: `69.15 kB` (`gzip: 16.98 kB`)
- `inputnumber-BeIMVP0_.js`: `35.68 kB` (`gzip: 8.79 kB`)
- `index-B-Yt5Lvh.css`: `~39 kB`
- PWA assets: `../static/sw.js`, `../static/workbox-efbd304a.js`

### ข้อสังเกตไม่ขวางการส่งมอบ (สำหรับพัฒนาต่อในอนาคต)
1. **Chunk Size Warning**: `index-j_a_Im2d.js` มีขนาด `602.81 kB` (`gzip: 163.56 kB`) สามารถแยก manualChunks ในอนาคตได้
2. **Legacy Templates Raw Emojis**: ฝั่ง SPA (`frontend/src/**/*.vue`) สะอาด 100% (0 emojis) แต่ไฟล์ legacy Jinja ใน `templates/` (`base.html`, `dashboard.html`, `monthly_budget_summary.html`) ยังคงมี emoji เดิมอยู่ตามขอบเขตที่แยกไว้ใน Wave 2
3. **Float Money & Dependency Audit**: `models.py` ยังเก็บจำนวนเงินเป็น `Float` และ `npm audit` baseline รายงาน 6 vulnerabilities (4 moderate, 2 high) ซึ่งอยู่นอกขอบเขตแพตช์ชุดนี้
4. **Optional Polish จาก `#24`**: ปุ่ม/chip รองบางจุดบนมือถือ (`HistoryView`, `ExpenseFilters`, `BudgetSettings`, `LunchRouletteView`) สูง `36–38px` และ mobile sheet ใน `AppHeader.vue` สามารถเพิ่ม body scroll lock / focus trap เพิ่มเติมได้ในอนาคต

---

## 7. ผลการรีวิวและอนุมัติรอบสุดท้ายจาก Carbon (WF-12 Final Sign-Off — #46)

- **ผลการพิจารณา**: **`CARBON REVIEW APPROVED`**
- **ผู้ตรวจทาน**: `wf12-carbon-r2` (`gemini-4-carbon-high`) — ตรวจทานรอบที่ 2 แบบ Read-Only 100% (ยืนยันว่าไม่แตะต้องไฟล์ใด ๆ ใน repo, ไม่รัน `npm run build`, ไม่ commit/push)
- **ขอบเขตการยืนยัน (`C1`–`C6`)**: ยืนยันว่าข้อบกพร่องทั้ง 6 รายการจากรอบแรก (`#24`) ได้รับการแก้ไขครบถ้วนทั้งใน source code และไฟล์ production build จริงใน `static/` โดยไม่พบ regression ใหม่:
  - **C1**: `HistoryView.vue:381-382` ใช้ `@edit`/`@delete` ผ่าน `ExpenseList.vue` และ `ExpenseCard.vue` (ไม่มี `"on-edit"`/`"on-delete"` ตกค้างใน `static/assets/HistoryView-yksccxmv.js`)
  - **C2**: `getTokenUserId` (base64url padding), `resolveActiveUserId()`, auto-`fetchMe()`, `useOffline({ getUserId })` และ `App.vue` watch `[isAuthenticated, user?.id]` (ยืนยันใน `static/assets/index-j_a_Im2d.js`)
  - **C3**: `api.py:1023` คืน `is_over_budget: False` เมื่อ `daily_budget` เป็น `None`/`<= 0` และแยกสถานะ `unavailable` / `unset` / `configured` ครบใน `ExpenseForm.vue`, `AddMultiExpenseView.vue`, `AddExpenseView.vue` และ `BudgetView.vue`
  - **C4**: `frontend/vite.config.ts:113` และ `static/sw.js:1` ใช้ `/(?:^|\/\/[^/]+)\/api\/(?!auth\/|profile|expenses\/export).*/i` พร้อม `NetworkFirst` (`networkTimeoutSeconds: 4`, `statuses: [200]`)
  - **C5**: `ExpenseFilters.vue:40-63` ใช้ local calendar helpers (local noon `12:00` + rollover guard) และ `date.ts` ใช้ `PLAIN_YMD_RE` แปลง ISO UTC เป็น `Asia/Bangkok` (ยืนยันใน `static/assets/date-DJlTXYLd.js` และ `HistoryView-yksccxmv.js`)
  - **C6**: `constants.ts:19` เปลี่ยน `CATEGORY_COLORS.online` เป็น `'#8C5B10'` (`--mango-dark`, ยืนยันใน `index-j_a_Im2d.js`) และไม่พบสีม่วง/ครามของ Tailwind ใน `frontend/src/**`

### ตารางคะแนน Technical & UX Scorecard (`#46`)

| มิติการประเมิน | สถานะ | คะแนน |
|---|:---:|:---:|
| Bug Completeness & Regressions | PASS | **10 / 10** |
| Motion Fluidity & GPU Discipline | PASS | **10 / 10** |
| Anti-AI-Slop Craft & Accessibility | PASS | **9.7 / 10** |
| Tests & Build Integrity | PASS | **10 / 10** |

### ผลตรวจยืนยันจากรอบรีวิวของ Carbon (`#46`)
- `python3 -m py_compile app.py api.py models.py forms.py config.py telegram_bot.py` → exit `0`
- `python3 -m unittest discover -s tests -v` → **25/25 OK** (`19.896s`)
- `cd frontend && npm test` → **23/23 pass, 0 fail** (3 suites, `486.58ms`)

### ข้อเสนอแนะเพิ่มเติมในอนาคต (Non-Blocking Future Polish)
- เมื่อยังไม่ได้ตั้ง `daily_budget` (`null`/`0`) และมียอดใช้จ่ายวันนี้ `GET /api/budget` คืน `remaining_today = -spent_today` ซึ่ง `BudgetView`/`DashboardView` แสดงสีปกติ (ไม่แดง/ไม่เตือนเกินงบแล้ว) ในอนาคตอาจเลือกแสดง `"—"` แทนค่าติดลบเพื่อให้สื่อความหมายสอดคล้องกับฟอร์มบันทึก

---

## 8. การยกระดับเพิ่มเติม (Follow-Up Polish, Bundle Splitting, Security Audit & Numeric Money — Phases 1–5)

เพื่อปิดข้อสังเกตและข้อเสนอแนะทั้งหมดจาก Section 6–7 ให้สมบูรณ์ ทีม Swarm ได้ดำเนินการยกระดับเพิ่มเติม 5 เฟส (`#53`, `#54`, `#56`, `#57`, `#59`) รวมถึงการแก้ไขครบทั้ง 3 จุดจากการรีวิวรอบที่ 3 ของ Carbon (`#61` → `#64`, `#65`) โดยคงความเข้ากันได้ของสัญญา API และผ่านชุดทดสอบครบ 100%

### 8.1 สรุปรายการยกระดับทั้ง 5 เฟส

| เฟส | Agent / Ref | ขอบเขตการเปลี่ยนแปลง | ไฟล์หลักที่แก้ไข | การทดสอบป้องกันซ้ำ |
|---|---|---|---|---|
| **Phase 1** | `p1-ux-a11y` (`#54`, `#64`) | **Mobile UX & Accessibility Polish**: แสดงสถานะยังไม่ตั้งงบรายวันอย่างชัดเจน (`DashboardView.vue` แสดง `"ตั้งเป้าหมาย"` + ยอด `"ใช้จ่ายวันนี้"`, `BudgetView.vue` แสดง `"—"` ใน `"ตั้งงบไว้"`/`"คงเหลือ"`, `BudgetSummary.daily_budget: number \| null`), ขยาย touch target รองเป็น `min-height: 44px` ใต้ `@media (hover: none), (pointer: coarse), (max-width: 767px)`, เพิ่ม focus trap (`Tab`/`Shift+Tab`) + `document.body.style.overflow = 'hidden'` lock & cleanup ใน `AppHeader.vue` พร้อมปิดเมนูอัตโนมัติเมื่อข้าม breakpoint ทั้ง desktop ↔ mobile | `types/budget.ts`, `DashboardView.vue`, `BudgetView.vue`, `HistoryView.vue`, `ExpenseFilters.vue`, `BudgetSettings.vue`, `LunchRouletteView.vue`, `AppHeader.vue` | `frontend/tests/motion.test.ts` (focus trap, body scroll lock & 44px coarse-pointer PostCSS check) |
| **Phase 2** | `p2-bundle-deps` (`#56`) | **Bundle Splitting, Dependency Cleanup & Security Audit**: ถอดแพ็กเกจที่ไม่ได้ใช้งาน (`zod`, `@vee-validate/zod`, `vee-validate`), แทน `useField` ใน `MenuSelector.vue` / `RestaurantSelector.vue` ด้วย `computed` binding, ปิดช่องโหว่ `npm audit` ทั้ง 6 รายการ (2 High + 4 Moderate → **0 vulnerabilities**) ด้วย targeted override `"workbox-build": { "glob": "^15.0.19" }` โดยไม่ลดรุ่น `vite-plugin-pwa@1.3.0` และไม่แตะ PrimeVue MIT overrides ทั้ง 5 รายการ, ตั้งค่า Vite 8 / Rolldown `build.rolldownOptions.output.codeSplitting.groups` แยก vendor chunks และให้ `vendor-charts` โหลดแบบ lazy-only | `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts`, `MenuSelector.vue`, `RestaurantSelector.vue` | `frontend/tests/motion.test.ts` (chunk size `< 500 kB`, entry `< 150 kB`, lazy `vendor-charts`, forbidden deps check) + `npm audit` |
| **Phase 3** | `p3-legacy-templates` (`#53`) | **Legacy Jinja Templates Zero Raw Emojis**: แทนที่ raw emoji ทั้ง 9 จุดใน 3 เทมเพลต (`base.html` 1 จุดเป็น inline vector SVG, `dashboard.html` 7 จุด, `monthly_budget_summary.html` 1 จุด) ด้วย Bootstrap Icons 1.11.3 พร้อม `aria-hidden="true"` — สแกนครบทั้ง 17 ไฟล์ใน `templates/**/*.html` พบ **0 raw emojis/pictographics** | `templates/base.html`, `templates/dashboard.html`, `templates/monthly_budget_summary.html` | `tests/test_api.py` (`test_legacy_templates_zero_raw_emojis`) |
| **Phase 4** | `p4-numeric-money` (`#57`, `#65`) | **Numeric(12, 2) Money Migration & Exact Decimal Math**: ย้ายคอลัมน์เงินทั้งหมด **13 คอลัมน์** ข้าม 5 โมเดล (`User.daily_budget`, `User.wishlist_price`, `Menu.price`, `Expense.price`, `OnlineOrder.price`, `OnlineOrder.shipping_cost`, `MonthlyBudget.monthly_income`, `fixed_internet`, `fixed_phone`, `fixed_water`, `fixed_electric`, `fixed_rent`, `fixed_other`) จาก `Float` เป็น `Numeric(12, 2, asdecimal=True)`, เพิ่ม `MAX_MONEY_VALUE` / `to_decimal` (ดัก `InvalidOperation` → `ValueError`) / `to_money_float`, คำนวณทุก endpoint/legacy/Telegram Bot ด้วย `Decimal` แบบไม่มี float drift พร้อม overflow guard (`<= 9,999,999,999.99` รวมถึงผลรวม `price + shipping_cost`), สร้าง Alembic migration `20261229_0002` และแก้บั๊กแฝง `current_app.config["ITEMS_PER_PAGE"]` ใน `app.py` | `models.py`, `api.py`, `forms.py`, `app.py`, `telegram_bot.py`, `migrations/versions/20261229_0002_numeric_money_columns.py` | `tests/test_api.py` (`test_numeric_money_columns_precision_and_no_float_drift`), `tests/test_telegram_bot.py` (`test_rejects_amount_exceeding_max_money_value`) |
| **Phase 5** | `p5-integrate-verify` (`#59`, R3) | **Integration Regression Tests, Final Build & Report**: เพิ่ม regression tests ฝั่ง Backend (+2 API +1 Telegram Bot) และ Frontend (+3), รัน production build และ full CI verification ตามลำดับครบทุกชุด และอัปเดตรายงานฉบับนี้ | `tests/test_api.py`, `tests/test_telegram_bot.py`, `frontend/tests/motion.test.ts`, `static/**`, `docs/bug-and-motion-audit-report.md` | Full CI matrix ด้านล่าง |

### 8.2 การแก้ไขตามผลการรีวิวรอบที่ 3 ของ Carbon (`#61` → `#64`, `#65`)

| # | ความรุนแรง | Owner | ไฟล์ที่แก้ไข | สาเหตุที่พบใน `#61` | แนวทางแก้ไข | Regression Test |
|---|:---:|---|---|---|---|---|
| R3-1 | **High** | `p4-numeric-money` (`#65`) | `models.py:26-38` | `to_decimal()` เรียก `.quantize()` นอก `try/except InvalidOperation` ทำให้ค่าใหญ่ (`>= 1e26` เช่น `1e30`, `"1e30"`, `"9"*30`) หลุดเป็น HTTP `500` แทน `400` | ครอบ `.quantize(...)` ด้วย `try ... except InvalidOperation as exc: raise ValueError(...) from exc` ทั้งสองสาขา และ export `MAX_MONEY_VALUE = Decimal("9999999999.99")` จาก `models.py` | `tests/test_api.py` (`1e30`, `"1e30"`, `"9"*30` → HTTP `400` ข้าม 4 endpoints) |
| R3-2 | **Med** | `p4-numeric-money` (`#65`) | `models.py`, `api.py`, `forms.py`, `app.py`, `telegram_bot.py` | ผลรวม `OnlineOrder.price + shipping_cost` (`6e9 + 5e9`), `telegram_bot.py`, และ legacy `forms.py`/`app.py` ขาด upper-bound guard `MAX_MONEY_VALUE` เสี่ยง PostgreSQL `Numeric(12, 2)` `DataError` | บังคับ `price + shipping_cost <= MAX_MONEY_VALUE` ใน `POST`/`PUT /api/orders` (HTTP `400` + rollback), เพิ่ม `max=9999999999.99` ใน `forms.py` 11 ฟิลด์, เพิ่ม guard ใน legacy `app.py` และคืนข้อความไทยสุภาพใน `telegram_bot.py` | `tests/test_api.py` (`6e9 + 5e9` `POST`/`PUT` → `400`), `tests/test_telegram_bot.py` (`test_rejects_amount_exceeding_max_money_value`) |
| R3-3 | **Low** | `p1-ux-a11y` (`#64`) | `frontend/src/components/common/AppHeader.vue:83-90` | `handleViewportChange` จัดการเฉพาะ mobile → desktop ทำให้ย่อหน้าจอจาก desktop → mobile ขณะเปิดเมนูเกิด `.mobile-dropdown-sheet` ที่ไม่ล็อก scroll และไม่ trap focus | ปิดเมนูอัตโนมัติทุกครั้งที่ข้าม breakpoint (`if (showMoreMenu.value) closeMoreMenu(false)`) พร้อมคลาย scroll lock หากค้างอยู่ และ rebuild `static/**` | `vue-tsc -b` + `npm run build` + `motion.test.ts` |

### 8.3 รายละเอียด Production Bundle หลังแยก Chunk และรีบิลด์ R3 (`static/assets/`)

หลังเปิดใช้ Rolldown `codeSplitting.groups` ขนาด Entry Chunk ลดลงจาก **`602.81 kB` → `44.26 kB`** (**ลดลง 92.7%**), ไม่มี chunk ใดเกิน `500 kB` (**0 chunk-size warnings**, **0 deprecation warnings**), และ `static/index.html` ไม่ preload `vendor-charts-*` (โหลดเฉพาะเมื่อเข้าหน้ากราฟ):

| Chunk (`static/assets/`) | Raw Size | Gzip Size | บทบาท / การโหลด |
|---|---:|---:|---|
| `index-L3PGFDyx.js` | `44.26 kB` | `13.21 kB` | App Entry (Initial) |
| `vendor-vue-0feglI1a.js` | `111.59 kB` | `43.06 kB` | Vue + Vue Router + Pinia (Initial preload) |
| `vendor-primevue-tBe_RB8A.js` | `131.19 kB` | `32.05 kB` | PrimeVue Core (Initial preload) |
| `vendor-offline-FsFZEWwb.js` | `156.31 kB` | `52.08 kB` | Axios + Dexie + Workbox (Initial preload) |
| `vendor-primevue-theme-C03KspUO.js` | `246.79 kB` | `32.93 kB` | PrimeVue Aura Theme Preset (Initial preload) |
| `vendor-charts-C3259biA.js` | `193.64 kB` | `67.24 kB` | Chart.js + vue-chartjs (**Lazy-only**, ไม่ preload ใน `index.html`) |
| `HistoryView-bgtVoP3f.js` | `340.70 kB` | `75.17 kB` | Route Chunk — หน้าประวัติรายการ (Lazy) |
| `DashboardView-DMd40Wue.js` | `21.77 kB` | `6.40 kB` | Route Chunk — หน้าหลักวันนี้ (Lazy) |
| `LunchRouletteView-qI_50aRN.js` | `21.17 kB` | `6.70 kB` | Route Chunk — สุ่มเมนูมื้อเที่ยง (Lazy) |
| `OnlineOrdersView-Z0hxc55_.js` | `20.12 kB` | `6.26 kB` | Route Chunk — สั่งซื้อออนไลน์ (Lazy) |
| `AnalyticsView-CHe-TICc.js` | `16.45 kB` | `5.46 kB` | Route Chunk — สถิติและกราฟ (Lazy) |
| `index-Dy7N1-dQ.css` | `39.52 kB` | `8.57 kB` | Global Stylesheet |
| PWA Precache (`sw.js`) | **76 entries** | **2,167.50 KiB** | `vite-plugin-pwa v1.3.0` (`generateSW`) |

### 8.4 ผลการตรวจสอบ CI หลังแก้ไข Carbon Round-3 (Authoritative Verification)

| รายการตรวจ | คำสั่ง | ผลรอบก่อน (R2) | ผลล่าสุด (Phase 5 + R3 Fixes) | สถานะ |
|---|---|---:|---:|:---:|
| Frontend Production Build + Prime MIT + `vue-tsc -b` | `cd frontend && npm run build` | 1.16s, 71 entries, 1 chunk warning | **876ms**, **9 Prime MIT packages**, `vue-tsc -b` exit `0`, **0 chunk/deprecation warnings**, **76 entries (2167.50 KiB)** | ผ่าน |
| Frontend Unit & Regression Tests | `cd frontend && npm test` | 23/23 pass (3 suites) | **26/26 pass, 0 fail** (3 suites, `196.61ms`) — `constants`: 6, `date`: 5, `motion`: 15 | ผ่าน |
| Security & Dependency Audit | `cd frontend && npm audit` | 6 vulnerabilities (2 High, 4 Mod) | **`found 0 vulnerabilities`** | ผ่าน |
| Python Syntax Check | `python3 -m py_compile app.py api.py models.py forms.py config.py telegram_bot.py migrations/versions/20261229_0002_numeric_money_columns.py` | exit `0` (6 ไฟล์) | **exit `0`** (รวม migration script 7 ไฟล์) | ผ่าน |
| Python Unit & Regression Tests | `python3 -m unittest discover -s tests -v` | 25/25 OK | **28/28 OK** (`22.444s`, 0 failures/warnings) — `test_api.py`: 21, `test_telegram_bot.py`: 7 | ผ่าน |
| Production CSS `:hover` AST Guard | `motion.test.ts` (PostCSS) | 71 guarded, 0 unguarded | **71 guarded, 0 unguarded** | ผ่าน |
| Zero Raw Emoji Scan (SPA + Legacy Templates) | `motion.test.ts` + `test_api.py` | SPA 0 / Legacy 9 | **SPA 0 hits / Legacy 17 templates 0 hits** | ผ่าน |

### 8.5 ผลการรีวิวและอนุมัติรอบที่ 3 จาก Carbon (Carbon Round-3 Final Sign-Off — `#70`)

- **สถานะปัจจุบัน**: เสร็จสิ้น — **CARBON REVIEW APPROVED (Round 3)** (`#70`, `gemini-4-carbon-high`)
- **ผู้ตรวจทาน**: `p6-carbon-r3` (`gemini-4-carbon-high`) — ตรวจทานซ้ำรอบที่ 3 แบบ Read-Only 100% ยืนยันว่าข้อบกพร่องทั้ง 3 รายการจาก `#61` (`R3-1` High, `R3-2` Medium, `R3-3` Low) ได้รับการแก้ไขครบถ้วนสมบูรณ์ทั้งใน source code และไฟล์ production bundle ใน `static/**` (`#64`, `#65`, `#67`) โดยไม่พบ regression ใด ๆ เพิ่มเติม

#### ตารางคะแนน Technical & UX Scorecard (Round 3 — `40 / 40`)

| มิติการประเมิน (Dimension) | สถานะ | คะแนน | สรุปผลการตรวจยืนยันเชิงเทคนิค |
|---|:---:|:---:|---|
| **1. Numeric Money & Migration Correctness** | **PASS** | **10 / 10** | คอลัมน์เงินทั้ง **13 คอลัมน์** ข้าม 5 โมเดลใช้ `Numeric(12, 2, asdecimal=True)`, `to_decimal()` แปลงผ่าน `str()` + `ROUND_HALF_UP` และดัก `InvalidOperation -> ValueError` ทั้งสองสาขา, บังคับ `MAX_MONEY_VALUE = Decimal("9999999999.99")` จากแหล่งเดียวครบทั้ง `api.py` (รวม `price + shipping_cost` พร้อม `rollback()`), `forms.py` (11 ฟิลด์), `app.py`, `telegram_bot.py` และ Alembic migration `20261229_0002` รองรับ upgrade/downgrade สะอาด |
| **2. UX, Accessibility & Motion Discipline** | **PASS** | **10 / 10** | สถานะยังไม่ตั้งงบรายวันชัดเจน (`DashboardView.vue`, `BudgetView.vue`, `types/budget.ts`), touch target รอง `>= 44px` ใต้ coarse/touch `@media` ครบ 5 ไฟล์, `AppHeader.vue` (ยืนยันใน `index-L3PGFDyx.js`) มี focus trap (`Tab`/`Shift+Tab`), body scroll lock/restore, `onUnmounted` cleanup และ `handleViewportChange()` ปิดเมนู+คลาย lock ทั้งสองทิศทางเมื่อข้าม breakpoint `767px`, คง GPU `translate3d` และ `:hover` AST guard (`71` guarded / `0` unguarded) |
| **3. Bundle Splitting, PWA & Dependency Security** | **PASS** | **10 / 10** | ถอด `zod`/`@vee-validate/zod`/`vee-validate` เกลี้ยง, `npm audit` **`0 vulnerabilities`** (PrimeVue MIT 9/9 ผ่านครบ), Rolldown `codeSplitting.groups` ลด entry เหลือ **`44.26 kB`** (`index-L3PGFDyx.js`, `-92.7%`), ทุก JS chunk `< 500 kB`, `vendor-charts-C3259biA.js` (`193.64 kB`) โหลดแบบ lazy-only และ Workbox `RegExpRoute` (`api-cache`, 76 precache entries) ใน `static/sw.js` ถูกต้องครบถ้วน |
| **4. Tests & Report Integrity** | **PASS** | **10 / 10** | Legacy Jinja ทั้ง 17 ไฟล์มี **0 raw emojis/pictographics**, regression tests ครอบคลุม `0.10 + 0.20` exact math, `10**10` / `1e30` / `"1e30"` / `"9"*30` / `6e9 + 5e9` overflow HTTP `400`, Telegram Bot upper-bound guard, chunk budget, focus trap/scroll lock, 44px touch targets และ forbidden deps พร้อมตัวเลขและ hash ในรายงานตรงกับไฟล์จริงทุกจุด |

#### ผลตรวจยืนยันแบบ Read-Only จาก Carbon (`#70`)
- `python3 -m py_compile app.py api.py models.py forms.py config.py telegram_bot.py migrations/versions/20261229_0002_numeric_money_columns.py` → **exit `0`**
- `python3 -m unittest discover -s tests -v` → **28/28 OK** (`21.057s`, `test_api.py`: 21, `test_telegram_bot.py`: 7)
- `cd frontend && npm test` → **26/26 pass, 0 fail** (3 suites, `223.75ms`)
- `cd frontend && npm audit` → **`found 0 vulnerabilities`**

#### หมายเหตุเพิ่มเติมสำหรับอนาคต (Non-Blocking Future Note)
- หากในอนาคตเปิดใช้งาน `PRAGMA foreign_keys = ON` บน SQLite connection ควรครอบ `PRAGMA foreign_keys=OFF/ON` รอบ `op.batch_alter_table(...)` ใน migration script ใหม่ ๆ (ค่าเริ่มต้นของ SQLite และโปรเจกต์ปัจจุบันเป็น `OFF` จึงรัน `upgrade`/`downgrade` ของ `20261229_0002` ได้ผ่านสะอาด 100%)

# Telegram Accessible / تلگرام دسترس‌پذیر

**English** | **[فارسی](#فارسی)**

A TalkBack-oriented accessibility patch kit and GitHub Actions build workflow for Telegram Android. This repository is **not** the official Telegram application.

- Application package: \`com.shamloo.telegram.accessible\`
- The package is separate from the official Telegram package, so both apps can be installed side by side.
- Default tested source baseline: **Telegram Android 13.4.4 (7407)**, pinned to commit \`7606ec2c479e52973bb7f6bee76ce30dfa925370\`.
- Accessibility changes are applied by \`scripts/apply-a11y.py\` and the bundled Mehran Latifi patch at \`scripts/mehran-a11y.patch\`.

> **Important:** The default commit is a known, fixed baseline. Choosing \`master\` or another moving branch asks GitHub Actions to fetch that branch's current tip when the workflow runs. New Telegram source changes can make accessibility patches incompatible; a successful source download does not guarantee a successful patch or build.

## Choosing the Telegram source

Run **Actions → Build APK → Run workflow** and set \`telegram_ref\`:

| Value | Meaning |
| --- | --- |
| Leave it empty | Uses the workflow's pinned default commit (13.4.4 / 7407). |
| \`master\` | Fetches the latest commit on Telegram's \`master\` branch at workflow run time. |
| A branch name | Fetches the current tip of that branch at run time. |
| A 40-character commit SHA | Builds that exact source commit, when GitHub can fetch it. |
| A tag | Fetches the source associated with that tag. |

For a reproducible build, use a full commit SHA or tag rather than a moving branch. The workflow deliberately does not reuse the Telegram source cache for branch names, because a branch can move between runs.

The default source commit is recorded in \`.github/workflows/build-apk.yml\`. Update this README and the workflow default together whenever the project adopts and tests a newer Telegram baseline.

## Build options

In **Actions → Build APK → Run workflow**:

- \`versions\`: \`all\`, \`universal\`, \`arm64-v8a (arm8a)\`, or \`armeabi-v7a (arm7)\`.
- \`telegram_ref\`: source branch, tag, or commit as described above.
- \`create_release\`: choose **Yes** to create a GitHub Release after all selected APK builds succeed; otherwise the APKs are uploaded as workflow artifacts.
- \`tag_name\`, \`release_title\`, and \`release_description\`: optional release metadata.

The workflow first checks release-tag availability, then builds the selected APK variants. A build may fall back from the release variant to a debug variant if the release build fails; the workflow marks such a release as a prerelease and records that fallback. A green workflow means the configured build steps completed; it does not replace accessibility testing on a real device.

## Required repository secrets

Configure these in **Settings → Secrets and variables → Actions**:

- \`TELEGRAM_API_ID\`
- \`TELEGRAM_API_HASH\`

For a stable signing identity across updates, also configure the signing secrets used by the workflow:

- \`A11Y_KEYSTORE_BASE64\`
- \`A11Y_STORE_PASSWORD\`
- \`A11Y_KEY_PASSWORD\`
- \`A11Y_KEY_ALIAS\`
- \`A11Y_APP_PACKAGE\` (the workflow currently sets the application package to \`com.shamloo.telegram.accessible\` in its package-name step).

**Signing warning:** If a persistent keystore is not configured, builds may be signed with a temporary or different key. Android may then refuse to install an update over an earlier build. Keep the keystore and its passwords private and backed up securely. Never commit signing keys or passwords to this repository.

## Patch application and failure handling

The workflow checks that the main accessibility script exists and is not obviously truncated. Any standalone \`.patch\` files found in \`patches/\` are applied with a strict sequence:

1. Try a normal Git patch check and apply.
2. If that cannot apply cleanly, try Git's three-way apply.
3. If both attempts fail, stop the job with a non-zero exit status.

Patch errors must not be hidden with \`|| true\`. The main accessibility script is then run against the checked-out Telegram source. Some individual compatibility routines in that script may still report warnings when source anchors have changed; inspect the build log and test the resulting app before treating a new Telegram baseline as supported.

The workflow's patch cache key is calculated from patch-related files so changes invalidate the relevant cached build inputs. Branch builds use a run-specific source cache key to avoid accidentally reusing an older branch snapshot.

## Features (TalkBack)

The following features are provided by the accessibility scripts and patches. Options marked **(setting)** are in **Settings → Accessible settings** unless noted.

### Chat list
- Chat name is announced before chat type; longer message preview.
- Last sent/received time is announced at the end.
- **(setting)** Contact online / last-seen status in preview (default on).
- **(setting)** Hide sponsored channel.
- **(setting)** Category filter: all, private chats, groups, channels, bots.
- Selected / unselected state is announced; Select all is available in More options.

### Reading messages
- Upload/download percentage announcements while TalkBack focus is on the message.
- File names are announced instead of long numeric identifiers.
- Reading by character and word inside a message.
- **(setting)** Media album grouping, admin/owner tags, download status, and user activity status.
- **(setting)** Solar (Persian) calendar for date headers, last seen, and topic rows.
- Download cancellation announcement.
- **(setting)** Touch click sound for opening chats or tapping messages.

### Message actions
- Long-press message menu support, including replies, files, and photos.
- Reorganized message actions, bot buttons, and reactions.
- Forward without quote and Forward to Saved Messages.
- **(setting)** Forward prompt, Forward here, message links and mentions, sender actions, and voice-message sharing options.

### Voice and audio
- Voice message quality choices: Low / Medium / High.
- Vibration when recording starts.
- **(setting)** Recording-start beep and beep output choice.
- **(setting)** Rewind and forward controls in the audio player.

### Menus, network, and other features
- **(setting)** Main menu styles, including current Telegram layout, popup menu, and classic drawer.
- **(setting)** Proxy shortcut in the chat-list toolbar.
- Accessible settings dialog remains open while options are changed.
- **(setting)** Ghost mode to suppress read receipts.
- **(setting)** Small-file auto-download: automatic, voice messages only, or none.
- Labels for otherwise unlabeled controls.
- Persian, English, and Arabic strings for the settings and strings introduced by this kit.

Feature availability can vary with the Telegram source revision. See the workflow log for patch warnings and test the built APK with TalkBack.

## Credits

Many accessibility improvements, including playback-position announcements and labels for unlabeled buttons, are based on the work of **Mehran Latifi** and his Telegram accessibility fork: <https://github.com/mehranlatifi83/Telegram>. Thank you.

## License and disclaimer

This repository contains patches intended for Telegram Android and is distributed under the applicable **GPL-2.0** terms. It is not affiliated with Telegram FZ-LLC. Use at your own risk.

---

# فارسی

این مخزن یک **کیت پچ دسترس‌پذیری و ساخت APK** برای تلگرام اندروید است و برنامهٔ رسمی تلگرام نیست.

- شناسهٔ بسته: \`com.shamloo.telegram.accessible\`
- برنامه با شناسهٔ جداگانه نصب می‌شود و می‌تواند کنار تلگرام رسمی وجود داشته باشد.
- نسخهٔ پایهٔ ثابت و آزمایش‌شدهٔ پیش‌فرض: **تلگرام اندروید ۱۳.۴.۴ (7407)** با کامیت
  \`7606ec2c479e52973bb7f6bee76ce30dfa925370\`.
- تغییرات دسترس‌پذیری با \`scripts/apply-a11y.py\` و پچ مهران لطیفی در \`scripts/mehran-a11y.patch\` اعمال می‌شوند.

> **نکتهٔ مهم:** مقدار پیش‌فرض Workflow یک کامیت ثابت است. اگر در ورودی \`telegram_ref\` عبارت \`master\` یا نام یک شاخهٔ متغیر را وارد کنی، هنگام اجرای Workflow آخرین وضعیت همان شاخه دریافت می‌شود. تغییرات جدید تلگرام ممکن است با پچ‌های دسترس‌پذیری سازگار نباشند؛ دریافت موفق سورس به معنی اعمال موفق پچ‌ها یا ساخت موفق APK نیست.

## انتخاب نسخهٔ سورس تلگرام

از مسیر **Actions ← Build APK ← Run workflow** ورودی \`telegram_ref\` را تنظیم کن:

| مقدار | نتیجه |
| --- | --- |
| خالی گذاشتن | استفاده از کامیت ثابت پیش‌فرض (۱۳.۴.۴ / 7407). |
| \`master\` | دریافت جدیدترین کامیت شاخهٔ \`master\` در زمان اجرای Workflow. |
| نام یک شاخه | دریافت آخرین وضعیت همان شاخه در زمان اجرا. |
| شمارهٔ کامل ۴۰ کاراکتری کامیت | دریافت دقیق همان کامیت، در صورتی که GitHub بتواند آن را واکشی کند. |
| نام یک تگ | دریافت سورس مربوط به همان تگ. |

برای بیلد قابل تکرار و قابل مقایسه، بهتر است از شمارهٔ کامل کامیت یا تگ استفاده کنی، نه شاخه‌ای که مرتب تغییر می‌کند. Workflow برای شاخه‌های متغیر از کش سورس استفادهٔ مجدد نمی‌کند تا نسخهٔ قدیمی شاخه اشتباهی دریافت نشود.

کامیت پیش‌فرض در فایل \`.github/workflows/build-apk.yml\` ثبت شده است. هر زمان نسخهٔ پایهٔ جدیدی را انتخاب و آزمایش کردیم، باید شمارهٔ نسخه و کامیت را هم‌زمان در README و مقدار پیش‌فرض Workflow به‌روز کنیم.

## تنظیمات ساخت APK

در **Actions ← Build APK ← Run workflow**:

- \`versions\`: ساخت همهٔ نسخه‌ها، universal، arm64-v8a (arm8a) یا armeabi-v7a (arm7).
- \`telegram_ref\`: شاخه، تگ یا کامیت سورس تلگرام.
- \`create_release\`: اگر **Yes** انتخاب شود، پس از موفقیت همهٔ بیلدهای انتخاب‌شده یک GitHub Release ساخته می‌شود؛ در غیر این صورت APKها به‌صورت Artifact در همان اجرای Workflow قرار می‌گیرند.
- \`tag_name\`، \`release_title\` و \`release_description\`: اطلاعات اختیاری انتشار.

Workflow ابتدا تنظیمات انتشار و آزاد بودن تگ را بررسی می‌کند و سپس نسخه‌های انتخاب‌شده را می‌سازد. اگر ساخت نسخهٔ Release شکست بخورد، Workflow ممکن است نسخهٔ Debug را به‌عنوان جایگزین بسازد؛ در این حالت انتشار به‌صورت prerelease علامت‌گذاری می‌شود و این موضوع در گزارش درج می‌شود. سبز شدن Workflow جای آزمایش واقعی برنامه با TalkBack را نمی‌گیرد.

## Secrets موردنیاز

در **Settings ← Secrets and variables ← Actions** این دو مقدار را تنظیم کن:

- \`TELEGRAM_API_ID\`
- \`TELEGRAM_API_HASH\`

برای اینکه نسخه‌های جدید روی نسخهٔ قبلی نصب شوند، کلید امضای ثابت نیز لازم است. Secrets مربوط به امضا:

- \`A11Y_KEYSTORE_BASE64\`
- \`A11Y_STORE_PASSWORD\`
- \`A11Y_KEY_PASSWORD\`
- \`A11Y_KEY_ALIAS\`
- \`A11Y_APP_PACKAGE\` (در حال حاضر مرحلهٔ تعیین نام بسته، شناسهٔ \`com.shamloo.telegram.accessible\` را تنظیم می‌کند.)

**هشدار امضا:** اگر keystore ثابت تنظیم نشده باشد، ممکن است هر بیلد با کلید موقت یا متفاوت امضا شود. در آن صورت اندروید ممکن است اجازه ندهد APK جدید روی نسخهٔ قبلی نصب شود. فایل keystore و رمزهای آن را امن و جدا از مخزن نگه دار و از آن‌ها نسخهٔ پشتیبان تهیه کن. هرگز کلید یا رمز امضا را داخل GitHub repository قرار نده.

## اعمال پچ‌ها و مدیریت خطا

Workflow وجود اسکریپت اصلی دسترس‌پذیری و اندازهٔ غیرعادی کوچک آن را بررسی می‌کند. هر فایل مستقل با پسوند \`.patch\` که در پوشهٔ \`patches/\` پیدا شود، با این ترتیب اعمال می‌شود:

1. ابتدا بررسی و اعمال عادی پچ با Git انجام می‌شود.
2. اگر پچ به شکل عادی اعمال نشود، روش سه‌طرفهٔ Git امتحان می‌شود.
3. اگر هر دو روش شکست بخورند، همان مرحله با کد خروج غیرصفر متوقف می‌شود.

خطای اعمال پچ نباید با \`|| true\` مخفی شود. سپس اسکریپت اصلی روی سورس دریافت‌شدهٔ تلگرام اجرا می‌شود. بعضی از توابع سازگاری داخل اسکریپت ممکن است در صورت تغییر ساختار سورس، هشدار بدهند و ادامه دهند؛ بنابراین گزارش کامل Workflow را بررسی کن و قبل از پشتیبانی از نسخهٔ جدید، APK را با TalkBack آزمایش کن.

کلید کش پچ‌ها از فایل‌های مرتبط محاسبه می‌شود تا با تغییر پچ‌ها ورودی‌های کش مناسب دوباره ساخته شوند. برای شاخه‌های متغیر نیز کلید کش سورس به اجرای همان Workflow اختصاص دارد تا snapshot قدیمی شاخه به اشتباه استفاده نشود.

## قابلیت‌ها (TalkBack)

قابلیت‌های زیر با اسکریپت‌ها و پچ‌های دسترس‌پذیری ارائه می‌شوند. گزینه‌های دارای علامت **(تنظیم)** در **Settings → Accessible settings** قرار دارند، مگر آنکه جای دیگری ذکر شده باشد.

### لیست چت
- ابتدا نام چت و سپس نوع آن خوانده می‌شود؛ پیش‌نمایش پیام طولانی‌تر است.
- زمان آخرین ارسال یا دریافت در پایان خوانده می‌شود.
- **(تنظیم)** وضعیت آنلاین یا آخرین بازدید مخاطب در پیش‌نمایش (پیش‌فرض روشن).
- **(تنظیم)** مخفی کردن کانال حامی.
- **(تنظیم)** فیلتر دسته‌بندی: همه، خصوصی، گروه‌ها، کانال‌ها و ربات‌ها.
- وضعیت انتخاب یا عدم انتخاب چت اعلام می‌شود و Select all در More options قرار دارد.

### خواندن پیام‌ها
- اعلام درصد آپلود و دانلود هنگامی که فوکوس TalkBack روی همان پیام است.
- خواندن نام واقعی فایل به‌جای شناسه‌های عددی طولانی.
- امکان حرکت حرف‌به‌حرف و کلمه‌به‌کلمه داخل پیام.
- **(تنظیم)** گروه‌بندی آلبوم رسانه، برچسب مدیر و مالک، وضعیت دانلود و وضعیت فعالیت کاربر.
- **(تنظیم)** تقویم خورشیدی برای سرستون تاریخ، آخرین بازدید و ردیف موضوع‌ها.
- اعلام لغو دانلود.
- **(تنظیم)** صدای لمس هنگام باز کردن چت یا لمس پیام.

### عملیات پیام
- پشتیبانی از منوی long-press برای پیام، پاسخ، فایل و عکس.
- مرتب‌سازی عملیات پیام، دکمه‌های ربات و واکنش‌ها.
- فوروارد بدون نقل‌قول و فوروارد به پیام‌های ذخیره‌شده.
- **(تنظیم)** پرسش هنگام فوروارد، فوروارد در همان چت، فهرست لینک‌ها و منشن‌ها، عملیات فرستنده و گزینه‌های اشتراک‌گذاری پیام صوتی.

### ویس و صدا
- انتخاب کیفیت پیام صوتی: Low / Medium / High.
- لرزش هنگام شروع ضبط.
- **(تنظیم)** بوق شروع ضبط و انتخاب خروجی صدای بوق.
- **(تنظیم)** دکمه‌های عقب و جلو در پخش‌کنندهٔ صدا.

### منوها، شبکه و سایر قابلیت‌ها
- **(تنظیم)** سبک‌های منوی اصلی تلگرام، شامل چیدمان فعلی، منوی popup و منوی کشویی کلاسیک.
- **(تنظیم)** میانبر پروکسی در نوار بالای فهرست چت.
- پنجرهٔ تنظیمات دسترس‌پذیری هنگام تغییر گزینه‌ها باز می‌ماند.
- **(تنظیم)** حالت روح برای جلوگیری از ارسال رسید خواندن.
- **(تنظیم)** دانلود خودکار فایل‌های کوچک: خودکار، فقط پیام صوتی یا هیچ‌کدام.
- برچسب‌گذاری کنترل‌هایی که نام قابل‌خواندن ندارند.
- متن‌های فارسی، انگلیسی و عربی برای تنظیمات و رشته‌هایی که این کیت اضافه می‌کند.

ممکن است با تغییر نسخهٔ سورس تلگرام، بعضی قابلیت‌ها نیاز به اصلاح داشته باشند. هشدارهای پچ را در گزارش Workflow بررسی کن و APK را با TalkBack آزمایش کن.

## قدردانی

بخش زیادی از بهبودهای دسترس‌پذیری، از جمله اعلام موقعیت پخش و برچسب‌گذاری دکمه‌های بدون نام، بر پایهٔ کار **مهران لطیفی** و فورک دسترس‌پذیری تلگرام اوست: <https://github.com/mehranlatifi83/Telegram>. از ایشان سپاسگزاریم.

## مجوز و سلب مسئولیت

این مخزن شامل پچ‌هایی برای تلگرام اندروید است و تابع شرایط مجوز **GPL-2.0** مربوط به آن‌هاست. این پروژه وابسته به Telegram FZ-LLC نیست و استفاده از آن با مسئولیت خود کاربر است.

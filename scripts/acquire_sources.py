"""Acquisition and metadata manifest generator for Milestone B.

Authoritative source collection from Azarbaijan Shahid Madani University.
"""

import hashlib
import io
import json
import sys
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlparse

import httpx
import jsonschema

if sys.platform == "win32" and isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path("d:/uni-AI-copilot")
RAW_DIR = BASE_DIR / "knowledge_base" / "raw"
MANIFESTS_DIR = BASE_DIR / "knowledge_base" / "manifests"
CATALOGS_DIR = MANIFESTS_DIR / "catalogs"

SCHEMA_PATH = BASE_DIR / "docs" / "contracts" / "source-record.schema.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36 (University RAG Research Agent - Milestone B)"
)

LAST_REQUEST_TIME: dict[str, float] = {}


def polite_get(client: httpx.Client, url: str) -> httpx.Response:
    parsed = urlparse(url)
    host = parsed.netloc
    now = time.time()
    last = LAST_REQUEST_TIME.get(host, 0.0)
    elapsed = now - last
    if elapsed < 2.0:
        time.sleep(2.0 - elapsed)
    LAST_REQUEST_TIME[host] = time.time()

    return client.get(url, timeout=35.0, follow_redirects=True)


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.text_parts: list[str] = []
        self.ignore_tags = {"script", "style", "noscript", "meta", "head"}
        self.current_tag: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.current_tag = tag
        if tag in ["p", "div", "h1", "h2", "h3", "h4", "li", "tr"]:
            self.text_parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self.current_tag not in self.ignore_tags:
            cleaned = data.strip()
            if cleaned:
                self.text_parts.append(cleaned + " ")

    def get_text(self) -> str:
        raw_text = "".join(self.text_parts)
        lines = [line.strip() for line in raw_text.split("\n") if line.strip()]
        return "\n\n".join(lines)


# Comprehensive target sources
TARGET_SOURCES = [
    # 1. University Administration
    {
        "source_id": "SRC-UNI-001",
        "document_id": "DOC-UNI-001",
        "title": "معرفی و تاریخچه دانشگاه شهید مدنی آذربایجان",
        "category": "university",
        "source_type": "html",
        "url": "https://www.azaruniv.ac.ir/?MID=27&id=161",
        "target_filename": "about_university.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "صفحه رسمی معرفی، تاریخچه، اهداف، جایگاه و ماموریت دانشگاه شهید مدنی آذربایجان.",
    },
    {
        "source_id": "SRC-UNI-002",
        "document_id": "DOC-UNI-002",
        "title": "راهنمای ساختمان‌ها و موقعیت مکانی پردیس دانشگاه",
        "category": "university",
        "source_type": "html",
        "url": "https://www.azaruniv.ac.ir/?pageid=15",
        "target_filename": "campus_buildings_guide.html",
        "mime_type": "text/html",
        "effective_date": "1403",
        "version": "1.0",
        "notes": "راهنمای ابنیه، پردیس اصلی و ایستگاه قطار اختصاصی دانشگاه.",
    },
    {
        "source_id": "SRC-UNI-003",
        "document_id": "DOC-UNI-003",
        "title": "راهنمای تلفن‌ها و اطلاعات تماس واحدهای دانشگاه",
        "category": "university",
        "source_type": "html",
        "url": "https://www.azaruniv.ac.ir/?pageid=39",
        "target_filename": "university_phone_directory.html",
        "mime_type": "text/html",
        "effective_date": "1403",
        "version": "1403",
        "notes": "دایرکتوری شماره تماس‌های حوزه ریاست، معاونت‌ها و دانشکده‌ها.",
    },
    {
        "source_id": "SRC-UNI-004",
        "document_id": "DOC-UNI-004",
        "title": "برنامه راهبردی دانشگاه شهید مدنی آذربایجان",
        "category": "university",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1396/pdf/%D8%A8%D8%B1%D9%86%D8%A7%D9%85%D9%87%20%D8%B1%D8%A7%D9%87%D8%A8%D8%B1%D8%AF%DB%8C%20%20%D8%AF%D8%A7%D9%86%D8%B4%DA%AF%D8%A7%D9%87/strategy.pdf",
        "target_filename": "university_strategic_plan.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1396-1404",
        "version": "سند راهبردی مصوب",
        "notes": "سند چشم‌انداز، ماموریت و اهداف کلان راهبردی دانشگاه.",
    },
    {
        "source_id": "SRC-UNI-005",
        "document_id": "DOC-UNI-005",
        "title": "نقشه راهنمای دانشگاه شهید مدنی آذربایجان به سه زبان",
        "category": "university",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1400/حوزه ریاست/روابط عمومی/متفرقه/ASMU Guide Map.pdf",
        "target_filename": "campus_guide_map_trilingual.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1400",
        "version": "ویرایش 1400",
        "notes": "نقشه تفصیلی محوطه دانشگاه و ساختمان‌های آموزشی و اداری.",
    },
    {
        "source_id": "SRC-UNI-006",
        "document_id": "DOC-UNI-006",
        "title": "شناسه و مشخصات مدیران دانشگاه (ویرایش اسفند ۱۴۰۲)",
        "category": "university",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1402/حوزه ریاست دانشگاه/ویرایش 14شناسه مدیران1402.12.27.pdf",
        "target_filename": "university_executives_directory_1402.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1402-12-27",
        "version": "ویرایش 14",
        "notes": "شناسنامه پستی و اداری مدیران حوزه ریاست و معاونت‌ها.",
    },
    # 2. Education & Academic Affairs
    {
        "source_id": "SRC-EDU-001",
        "document_id": "DOC-EDU-001",
        "title": "تقویم آموزشی رسمی دانشگاه سال تحصیلی ۱۴۰۵-۱۴۰۶",
        "category": "education",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads/user/2/1405/معاونت ها/آموزش/تقویم جدید 1406/تقویم آموزشی 1406.pdf",
        "target_filename": "academic_calendar_1405_1406.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1405-1406",
        "version": "مصوب شورای آموزشی",
        "notes": "جدول زمان‌بندی انتخاب واحد، حذف و اضافه، شروع کلاس‌ها و ایام امتحانات.",
    },
    {
        "source_id": "SRC-EDU-002",
        "document_id": "DOC-EDU-002",
        "title": "راهنمای چگونگی و مراحل ثبت‌نام نهایی دانشجویان کارشناسی",
        "category": "education",
        "source_type": "pdf",
        "url": "https://amozeshi.azaruniv.ac.ir/uploads/user/10/واحدی/اطلاعیه نهایی ثبت نام کارشنا.pdf",
        "target_filename": "bachelor_enrollment_guide.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1404-1405",
        "version": "1404",
        "notes": "دستورالعمل جامع ثبت‌نام الکترونیکی و حضوری، تحویل مدارک و شهریه دانشجویان کارشناسی.",
    },
    {
        "source_id": "SRC-EDU-003",
        "document_id": "DOC-EDU-003",
        "title": "دستورالعمل ثبت‌نام پذیرفته‌شدگان کارشناسی ارشد",
        "category": "education",
        "source_type": "pdf",
        "url": "https://amozeshi.azaruniv.ac.ir/uploads/user/10/واحدی/اطلاعیه ثبت نام کارشناسی ارش.pdf",
        "target_filename": "masters_enrollment_guide.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1404-1405",
        "version": "1404",
        "notes": "مراحل ثبت‌نام در سامانه سما، مدارک نظام وظیفه، تاییدیه تحصیلی و تایید اولیه مدارک کارشناسی ارشد.",
    },
    {
        "source_id": "SRC-EDU-004",
        "document_id": "DOC-EDU-004",
        "title": "راهنمای تسویه حساب الکترونیکی دانشجویان",
        "category": "education",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1400/معاونت آموزشی و تحصیلات تکمیلی/ PDF/tasfi-e-hesab.pdf",
        "target_filename": "electronic_clearance_guide.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1400",
        "version": "1.0",
        "notes": "راهنمای تصویری مراحل تسویه حساب آنلاین دانش‌آموختگان در پورتال آموزشی.",
    },
    {
        "source_id": "SRC-EDU-005",
        "document_id": "DOC-EDU-005",
        "title": "نظامنامه اخلاق آموزش دانشگاه شهید مدنی آذربایجان",
        "category": "education",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1400/معاونت آموزشی و تحصیلات تکمیلی/ PDF/اخلاق آموزش.pdf",
        "target_filename": "educational_ethics_charter.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1400",
        "version": "1400",
        "notes": "اصول اخلاق حرفه‌ای تدریس، تعهدات آموزشی استاد و دانشجو و موازین صداقت آکادمیک.",
    },
    # 3. Regulations & Bylaws
    {
        "source_id": "SRC-REG-001",
        "document_id": "DOC-REG-001",
        "title": "شیوه‌نامه اجرایی آیین‌نامه انضباطی دانشجویان (شهریور ۱۴۰۳)",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://daneshjoe.azaruniv.ac.ir/uploads//User/12/شورای انظباطی/1403/شیوه نامه شهریور 1403.pdf",
        "target_filename": "student_disciplinary_guideline_1403.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1403-06",
        "version": "شهریور 1403",
        "notes": "شیوه‌نامه مصوب وزارت علوم و بهداشت، حدود اختیارات شورای انضباطی بدوی و تجدیدنظر.",
    },
    {
        "source_id": "SRC-REG-002",
        "document_id": "DOC-REG-002",
        "title": "مرامنامه انضباطی دانشجویان دانشگاه",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://daneshjoe.azaruniv.ac.ir/uploads//User/12/شورای انظباطی/1403/مرامنامه انض.pdf",
        "target_filename": "student_disciplinary_charter.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1403",
        "version": "1403",
        "notes": "اصول رفتاری، ضوابط حضور در خوابگاه و اماکن دانشگاهی.",
    },
    {
        "source_id": "SRC-REG-003",
        "document_id": "DOC-REG-003",
        "title": "آیین‌نامه کمیسیون بررسی موارد خاص دانشگاه",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://daneshjoe.azaruniv.ac.ir/uploads//User/12/کمسیون برسی موارد خاص/14000518آیین نامه جدی.pdf",
        "target_filename": "special_cases_commission_bylaw.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1400-05-18",
        "version": "1400",
        "notes": "ضوابط تمدید سنوات، بازگشت به تحصیل، مرخصی تحصیلی اضطراری و حذف ترم پزشکی.",
    },
    {
        "source_id": "SRC-REG-004",
        "document_id": "DOC-REG-004",
        "title": "آیین‌نامه شوراهای صنفی دانشجویان دانشگاه‌های کشور",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://daneshjoe.azaruniv.ac.ir/uploads//User/12/مدیریت اموردانشجویی/students_union_13950219.pdf",
        "target_filename": "students_union_council_bylaw.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1395-02-19",
        "version": "مصوب وزیر عتف",
        "notes": "ضوابط انتخابات، وظایف و اختیارات شوراهای صنفی دانشجویی.",
    },
    {
        "source_id": "SRC-REG-005",
        "document_id": "DOC-REG-005",
        "title": "شیوه‌نامه اجرایی شوراهای صنفی دانشجویان",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://daneshjoe.azaruniv.ac.ir/uploads//User/12/مدیریت اموردانشجویی/1_12.pdf",
        "target_filename": "students_union_council_procedures.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1395",
        "version": "دستورالعمل اجرایی",
        "notes": "فرآیند نامزدی، نظارت بر انتخابات و فعالیت‌های صنفی در خوابگاه‌ها و دانشکده‌ها.",
    },
    {
        "source_id": "SRC-REG-006",
        "document_id": "DOC-REG-006",
        "title": "آیین‌نامه استخدامی اعضای هیات علمی دانشگاه",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1403/معاونت اداری و مالی/آئین نامه ها/هیات علمی(آیین نامه جدید).pdf",
        "target_filename": "faculty_employment_bylaws.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1403",
        "version": "آیین‌نامه جدید مصوب",
        "notes": "مقررات استخدامی، ارتقاء مرتبه، پایه‌های تشویقی، مرخصی و بازنشستگی اعضای هیات علمی.",
    },
    {
        "source_id": "SRC-REG-007",
        "document_id": "DOC-REG-007",
        "title": "آیین‌نامه استخدامی اعضای غیر هیات علمی دانشگاه",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1405/حوزه ریاست و روابط عمومی/امور حقوقی/63e220_26آیین-نامه-استخدامی-اعضای-غیرهیات-علمی-1404-compressed.pdf",
        "target_filename": "staff_employment_bylaws.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1404",
        "version": "1404",
        "notes": "ضوابط استخدامی، ساعات کاری، حقوق و مزایا، ارزیابی و انضباط کارکنان غیرهیات علمی.",
    },
    {
        "source_id": "SRC-REG-008",
        "document_id": "DOC-REG-008",
        "title": "آیین‌نامه سازماندهی و تشکیلات دانشگاه",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1400/حوزه ریاست/منوی حوزه در وبسایت/آیین نامه سازماندهی و تشکیلات.pdf",
        "target_filename": "university_organization_bylaws.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1400",
        "version": "1400",
        "notes": "شرح وظایف و ساختار سازمانی مدیریت‌ها و ادارات تابعه دانشگاه.",
    },
    {
        "source_id": "SRC-REG-009",
        "document_id": "DOC-REG-009",
        "title": "آیین‌نامه مالی و معاملاتی دانشگاه شهید مدنی آذربایجان",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1400/حوزه ریاست/منوی حوزه در وبسایت/آیین نامه مالی و معاملاتی دانشگاه.pdf",
        "target_filename": "financial_transactional_bylaws.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1400",
        "version": "1400",
        "notes": "مقررات مناقصات، مزایدات، قراردادها و امور مالی دانشگاه.",
    },
    {
        "source_id": "SRC-REG-010",
        "document_id": "DOC-REG-010",
        "title": "صورتجلسه مصوبات هیات امنای دانشگاه (مرداد ۱۴۰۱)",
        "category": "regulations",
        "source_type": "pdf",
        "url": "https://www.azaruniv.ac.ir/uploads//User/2/1401/حوزه ریاست دانشگاه/هیات امنا/صورتجلسه هیات امنا مرداد سال 1401.pdf",
        "target_filename": "board_of_trustees_minutes_1401.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1401-04-28",
        "version": "دوره پنجم نشست چهارم",
        "notes": "تصویب تشکیلات، بودجه، ساختار رشته‌ها و تعرفه‌های دانشگاه.",
    },
    # 4. Student Affairs & Welfare
    {
        "source_id": "SRC-SA-001",
        "document_id": "DOC-SA-001",
        "title": "منشور حقوق دانشجو در دانشگاه شهید مدنی آذربایجان",
        "category": "student_affairs",
        "source_type": "pdf",
        "url": "https://daneshjoe.azaruniv.ac.ir/uploads//User/12/مدیریت اموردانشجویی/منشور حقوق دانشجو.pdf",
        "target_filename": "student_rights_charter.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1401",
        "version": "1401",
        "notes": "حقوق آموزشی، صنفی، فرهنگی، انضباطی و رفاهی دانشجویان.",
    },
    {
        "source_id": "SRC-SA-002",
        "document_id": "DOC-SA-002",
        "title": "پرتال معاونت دانشجویی دانشگاه و خدمات رفاهی",
        "category": "student_affairs",
        "source_type": "html",
        "url": "https://daneshjoe.azaruniv.ac.ir/",
        "target_filename": "student_affairs_portal.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "صفحه پورتال اصلی معاونت دانشجویی شامل ادارات رفاه، تغذیه، خوابگاه و تربیت بدنی.",
    },
    {
        "source_id": "SRC-SA-003",
        "document_id": "DOC-SA-003",
        "title": "اطلاعیه واریز کارمزد بررسی پرونده در کمیسیون بررسی موارد خاص",
        "category": "student_affairs",
        "source_type": "html",
        "url": "https://daneshjoe.azaruniv.ac.ir/News/844/%d9%81%db%8c%d8%b4-%d9%88%d8%a7%d8%b1%db%8c%d8%b2%db%8c-%d8%a8%d8%b1%d8%a7%db%8c-%d8%af%d8%b1%d8%ae%d9%88%d8%a7%d8%b3%d8%aa%d9%87%d8%a7%db%8c-%da%a9%d9%85%db%8c%d8%b3%db%8c%d9%88%d9%86-%d8%a8%d8%b1%d8%b1%d8%b3%db%8c-%d9%85%d9%88%d8%a7%d8%b1%d8%af-%d8%ae%d8%a7%d8%b5-%d8%af%d8%a7%d9%86%d8%b4%da%af%d8%a7%d9%87.html",
        "target_filename": "special_cases_payment_instruction.html",
        "mime_type": "text/html",
        "effective_date": "1403",
        "version": "1403",
        "notes": "دستورالعمل پرداخت هزینه بررسی پرونده و شماره حساب اختصاصی دانشگاه.",
    },
    # 5. Research & Technology
    {
        "source_id": "SRC-RES-001",
        "document_id": "DOC-RES-001",
        "title": "پرتال معاونت پژوهش و فناوری دانشگاه شهید مدنی آذربایجان",
        "category": "research",
        "source_type": "html",
        "url": "https://research.azaruniv.ac.ir/",
        "target_filename": "research_portal.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "صفحه پورتال معاونت پژوهشی، کتابخانه، مراکز تحقیقاتی و ارزیابی مقالات.",
    },
    # 6. Faculties & Academic Departments
    {
        "source_id": "SRC-FAC-001",
        "document_id": "DOC-FAC-001",
        "title": "پرتال و گروه‌های آموزشی دانشکده فنی و مهندسی",
        "category": "faculties",
        "source_type": "html",
        "url": "https://eng.azaruniv.ac.ir/",
        "target_filename": "faculty_engineering.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "معرفی دانشکده فنی و مهندسی (گروه‌های مهندسی برق، عمران، مکانیک، شیمی).",
    },
    {
        "source_id": "SRC-FAC-002",
        "document_id": "DOC-FAC-002",
        "title": "پرتال و گروه‌های آموزشی دانشکده علوم پایه",
        "category": "faculties",
        "source_type": "html",
        "url": "https://science.azaruniv.ac.ir/",
        "target_filename": "faculty_basic_sciences.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "معرفی دانشکده علوم پایه (گروه‌های فیزیک، شیمی، ریاضی، زیست‌شناسی).",
    },
    {
        "source_id": "SRC-FAC-003",
        "document_id": "DOC-FAC-003",
        "title": "پرتال دانشکده فناوری اطلاعات و مهندسی کامپیوتر",
        "category": "faculties",
        "source_type": "html",
        "url": "https://it.azaruniv.ac.ir/",
        "target_filename": "faculty_computer_it.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "معرفی دانشکده مهندسی کامپیوتر و فناوری اطلاعات، گروه‌ها و اساتید.",
    },
    {
        "source_id": "SRC-FAC-004",
        "document_id": "DOC-FAC-004",
        "title": "پرتال و گروه‌های آموزشی دانشکده کشاورزی",
        "category": "faculties",
        "source_type": "html",
        "url": "https://agri.azaruniv.ac.ir/",
        "target_filename": "faculty_agriculture.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "معرفی دانشکده کشاورزی، مزارع پژوهشی و گروه‌های آموزشی زراعت و باغبانی.",
    },
    {
        "source_id": "SRC-FAC-005",
        "document_id": "DOC-FAC-005",
        "title": "پرتال دانشکده ادبیات و علوم انسانی",
        "category": "faculties",
        "source_type": "html",
        "url": "https://lit.azaruniv.ac.ir/",
        "target_filename": "faculty_literature_humanities.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "معرفی گروه‌های زبان و ادبیات فارسی، انگلیسی، عربی و جغرافیا.",
    },
    {
        "source_id": "SRC-FAC-006",
        "document_id": "DOC-FAC-006",
        "title": "پرتال دانشکده علوم تربیتی و روانشناسی",
        "category": "faculties",
        "source_type": "html",
        "url": "https://ed.azaruniv.ac.ir/",
        "target_filename": "faculty_educational_sciences.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "معرفی گروه‌های روانشناسی، مدیریت آموزشی و علوم تربیتی.",
    },
    {
        "source_id": "SRC-FAC-007",
        "document_id": "DOC-FAC-007",
        "title": "پرتال دانشکده الهیات و معارف اسلامی",
        "category": "faculties",
        "source_type": "html",
        "url": "https://theo.azaruniv.ac.ir/",
        "target_filename": "faculty_theology.html",
        "mime_type": "text/html",
        "effective_date": "1403-1404",
        "version": "1.0",
        "notes": "معرفی گروه‌های علوم قرآن و حدیث، فقه و حقوق اسلامی و معارف اسلامی.",
    },
    # 7. Forms & Templates
    {
        "source_id": "SRC-FORM-001",
        "document_id": "DOC-FORM-001",
        "title": "فرم شماره ۱ تقاضای پذیرش بدون آزمون استعدادهای درخشان (Word)",
        "category": "forms",
        "source_type": "docx",
        "url": "https://amozeshi.azaruniv.ac.ir/uploads/user/10/واحدی/فرم شماره 1.docx",
        "target_filename": "talent_admission_application_form1.docx",
        "mime_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "effective_date": "1405-1406",
        "version": "فرم 1",
        "notes": "فرم مشخصات داوطلب، سوابق آموزشی و پژوهشی متقاضیان پذیرش بدون آزمون.",
    },
    {
        "source_id": "SRC-FORM-002",
        "document_id": "DOC-FORM-002",
        "title": "فرم شماره ۲ تایید معدل و رتبه متقاضی پذیرش استعداد درخشان (Word)",
        "category": "forms",
        "source_type": "docx",
        "url": "https://amozeshi.azaruniv.ac.ir/uploads/user/10/واحدی/فرم شماره 2.docx",
        "target_filename": "talent_admission_gpa_verification_form2.docx",
        "mime_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "effective_date": "1405-1406",
        "version": "فرم 2",
        "notes": "فرم تاییدیه رسمی دانشگاه مبدا برای معدل کل و رتبه در میان هم‌ورودی‌ها.",
    },
    {
        "source_id": "SRC-FORM-003",
        "document_id": "DOC-FORM-003",
        "title": "فرم تسویه حساب اعضای غیر هیات علمی دانشگاه",
        "category": "forms",
        "source_type": "pdf",
        "url": "https://emuniv.azaruniv.ac.ir/uploads//User/8/فرم تسویه حساب اعضای غیر هیات علمی .pdf",
        "target_filename": "clearance_form_staff.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1403",
        "version": "1.0",
        "notes": "فرم اداری تسویه حساب شاغلین غیر هیات علمی دانشگاه.",
    },
    {
        "source_id": "SRC-FORM-004",
        "document_id": "DOC-FORM-004",
        "title": "فرم تسویه حساب اعضای هیات علمی دانشگاه",
        "category": "forms",
        "source_type": "pdf",
        "url": "https://emuniv.azaruniv.ac.ir/uploads//User/8/فرم تسویه حساب اعضای هیأت علمی.pdf",
        "target_filename": "clearance_form_faculty.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1403",
        "version": "1.0",
        "notes": "فرم اداری تسویه حساب و فراغت از خدمت اعضای هیات علمی.",
    },
    {
        "source_id": "SRC-FORM-005",
        "document_id": "DOC-FORM-005",
        "title": "فرم تعهدنامه دریافت حق مسکن کارکنان دانشگاه",
        "category": "forms",
        "source_type": "pdf",
        "url": "https://emuniv.azaruniv.ac.ir/uploads//User/8/تعهدنامه حق مسکن.pdf",
        "target_filename": "housing_allowance_commitment_form.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1403",
        "version": "1.0",
        "notes": "فرم رسمی تعهد مسکن جهت اعمال در فیش حقوقی.",
    },
    {
        "source_id": "SRC-FORM-006",
        "document_id": "DOC-FORM-006",
        "title": "جدول تعهدات بیمه درمان تکمیلی و پوشش‌های درمانی دانشگاه",
        "category": "forms",
        "source_type": "pdf",
        "url": "https://emuniv.azaruniv.ac.ir/uploads//User/8/جدول تعهدات درمان تکمیلی کارکنان و بازنشستگاه دانشگاه شهید مدنی آذربایجان در سال 1405.pdf",
        "target_filename": "supplementary_insurance_schedule_1405.pdf",
        "mime_type": "application/pdf",
        "effective_date": "1405-1406",
        "version": "1405",
        "notes": "سقف تعهدات بیمارستانی، پاراکلینیکی، دندانپزشکی و دارو کارکنان و بازنشستگان.",
    },
    # 8. Announcements & Circulars
    {
        "source_id": "SRC-ANN-001",
        "document_id": "DOC-ANN-001",
        "title": "اطلاعیه چگونگی و مراحل ثبت‌نام دانشجویان ورودی جدید کارشناسی",
        "category": "announcements",
        "source_type": "html",
        "url": "https://amozeshi.azaruniv.ac.ir/News/205/اطلاعیه-چگونگی-و-مراحل-ثبت-نام-دانشجویان-ورودی‌-جدید-در-مقطع-تحصیلی-‏کارشناسی-سال-تحصیلی-1405-1404-،-دانشگاه-شهید-مدنی-آذربایجان.html",
        "target_filename": "announcement_undergrad_enrollment_1404.html",
        "mime_type": "text/html",
        "effective_date": "1404-1405",
        "version": "1404-07",
        "notes": "اطلاعیه زمان‌بندی ثبت‌نام، تاییدیه تحصیلی و تشکیل پرونده کارشناسی.",
    },
    {
        "source_id": "SRC-ANN-002",
        "document_id": "DOC-ANN-002",
        "title": "اطلاعیه چگونگی ثبت‌نام دانشجویان ورودی جدید کارشناسی ارشد",
        "category": "announcements",
        "source_type": "html",
        "url": "https://amozeshi.azaruniv.ac.ir/News/204/اطلاعیه-چگونگی-و-مراحل-ثبت-نام-دانشجویان-ورودی‌-جدید-در-مقطع-تحصیلی-‏کارشناسی-ارشد--سال-تحصیلی-1405-1404،-دانشگاه-شهید-مدنی-آذربایجان.html",
        "target_filename": "announcement_postgrad_enrollment_1404.html",
        "mime_type": "text/html",
        "effective_date": "1404-1405",
        "version": "1404-06",
        "notes": "اطلاعیه رسمی ثبت‌نام اینترنتی، آزمون‌های بسندگی و زمان تحویل مدارک ارشد.",
    },
    {
        "source_id": "SRC-ANN-003",
        "document_id": "DOC-ANN-003",
        "title": "فراخوان پذیرش بدون آزمون استعدادهای درخشان در مقطع کارشناسی ارشد",
        "category": "announcements",
        "source_type": "html",
        "url": "https://amozeshi.azaruniv.ac.ir/News/208/آگهی-پذیرش-بدون-آزمون-دانشجو-از-طریق-آیین‌نامه-استعدادهای-درخشان-دانشگاه-شهید-مدنی-‏آذربایجان-در-مقطع-کارشناسی-ارشد-برای-سال-تحصیلی-1406-1405‏.html",
        "target_filename": "announcement_talent_admission_masters.html",
        "mime_type": "text/html",
        "effective_date": "1405-1406",
        "version": "1405",
        "notes": "ضوابط پذیرش ۲۰ درصد برتر هم‌ورودی‌ها بر اساس آیین‌نامه استعدادهای درخشان عتف.",
    },
    {
        "source_id": "SRC-ANN-004",
        "document_id": "DOC-ANN-004",
        "title": "فراخوان پذیرش بدون آزمون دوره دکتری تخصصی (Ph.D)",
        "category": "announcements",
        "source_type": "html",
        "url": "https://amozeshi.azaruniv.ac.ir/News/209/آگهي-پذيرش-بدون-آزمون-دوره-دكتري-تخصصي-‏‎(Ph-D)‎‏-‏براي-نیمسال-اول-سال-تحصیلي-06-1405‏.html",
        "target_filename": "announcement_talent_admission_phd.html",
        "mime_type": "text/html",
        "effective_date": "1405-1406",
        "version": "1405",
        "notes": "شرایط معدل کارشناسی ارشد، مقالات ISI و علمی پژوهشی متقاضیان دکتری بدون آزمون.",
    },
    {
        "source_id": "SRC-ANN-005",
        "document_id": "DOC-ANN-005",
        "title": "اطلاعیه برگزاری دوره هفتم آزمون بسندگی زبان انگلیسی ویژه دانشجویان دکتری",
        "category": "announcements",
        "source_type": "html",
        "url": "https://amozeshi.azaruniv.ac.ir/News/203/برگزاری-دوره-هفتم-بسندگی-زبان-انگلیسی-برای-دانشجویان-دکتری‏.html",
        "target_filename": "announcement_phd_english_proficiency_test.html",
        "mime_type": "text/html",
        "effective_date": "1404",
        "version": "دوره 7",
        "notes": "تاریخ ثبت‌نام، منابع آزمون و حدنصاب نمره قبولی در آزمون زبان دکتری دانشگاه.",
    },
]


def load_schema() -> dict[str, Any]:
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return cast(dict[str, Any], json.load(f))


def main() -> None:
    schema = load_schema()
    validator = jsonschema.Draft202012Validator(schema)

    CATALOGS_DIR.mkdir(parents=True, exist_ok=True)
    for cat in [
        "university",
        "education",
        "regulations",
        "student_affairs",
        "research",
        "faculties",
        "forms",
        "announcements",
    ]:
        (RAW_DIR / cat).mkdir(parents=True, exist_ok=True)

    headers = {"User-Agent": USER_AGENT}
    client = httpx.Client(headers=headers, follow_redirects=True)

    manifest_records: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    failed_sources: list[dict[str, Any]] = []

    print(f"Starting batch acquisition of {len(TARGET_SOURCES)} high-value university sources...")

    for idx, item in enumerate(TARGET_SOURCES, start=1):
        s_id = item["source_id"]
        title = item["title"]
        cat = item["category"]
        url = item["url"]
        fname = item["target_filename"]
        target_path = RAW_DIR / cat / fname
        rel_path = f"{cat}/{fname}"

        print(f"\n[{idx}/{len(TARGET_SOURCES)}] Processing {s_id}: {title}")
        print(f"  URL: {url}")

        try:
            # Check if already downloaded on disk
            if target_path.exists() and target_path.stat().st_size > 0:
                print(f"  Found existing file on disk: {target_path.stat().st_size:,} bytes")
                with open(target_path, "rb") as f:
                    content_bytes = f.read()
            else:
                resp = polite_get(client, url)
                if resp.status_code >= 400:
                    print(f"  FAILED: HTTP {resp.status_code}")
                    failed_sources.append(
                        {
                            "source_id": s_id,
                            "title": title,
                            "category": cat,
                            "url": url,
                            "status_code": resp.status_code,
                            "error": f"HTTP {resp.status_code}",
                        }
                    )
                    continue

                content_bytes = resp.content
                if len(content_bytes) == 0:
                    print("  FAILED: Empty response byte stream")
                    failed_sources.append(
                        {
                            "source_id": s_id,
                            "title": title,
                            "category": cat,
                            "url": url,
                            "error": "Empty response body",
                        }
                    )
                    continue

                with open(target_path, "wb") as f:
                    f.write(content_bytes)

            file_hash = compute_sha256(content_bytes)

            # If HTML, extract a clean readable text representation alongside it
            if item["source_type"] == "html":
                try:
                    extractor = HTMLTextExtractor()
                    extractor.feed(content_bytes.decode("utf-8", errors="replace"))
                    extracted_text = extractor.get_text()
                    md_path = RAW_DIR / cat / f"{fname}.md"
                    with open(md_path, "w", encoding="utf-8") as f_md:
                        f_md.write(f"# {title}\n\n")
                        f_md.write(f"- **Source ID**: `{s_id}`\n")
                        f_md.write(f"- **Source URL**: {url}\n")
                        f_md.write(f"- **Category**: `{cat}`\n")
                        f_md.write(
                            f"- **Retrieved At**: {datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}\n"
                        )
                        f_md.write(f"- **SHA-256**: `{file_hash}`\n\n---\n\n")
                        f_md.write(extracted_text)
                except Exception as ex:
                    print(f"  Note: Failed to extract markdown preview: {ex}")

            retrieved_time = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

            record: dict[str, Any] = {
                "source_id": s_id,
                "document_id": item["document_id"],
                "title": title,
                "category": cat,
                "source_type": item["source_type"],
                "source_url": url,
                "local_path": rel_path,
                "language": "fa",
                "mime_type": item["mime_type"],
                "retrieved_at": retrieved_time,
                "published_at": None,
                "effective_date": item.get("effective_date"),
                "version": item.get("version"),
                "access_level": "public",
                "acquisition_status": "acquired",
                "sha256": file_hash,
                "notes": item.get("notes"),
            }

            # Validate against SourceRecord schema
            errors = list(validator.iter_errors(record))
            if errors:
                print(f"  SCHEMA VALIDATION ERROR for {s_id}:")
                for err in errors:
                    print(f"    - {err.message}")
                raise ValueError(f"Schema violation on {s_id}")

            manifest_records.append(record)
            seen_hashes.add(file_hash)
            print(
                f"  VALID RECORD: {rel_path} ({len(content_bytes):,} bytes, SHA-256: {file_hash[:16]}...)"
            )

        except Exception as e:
            print(f"  EXCEPTION while acquiring {s_id}: {type(e).__name__} - {e}")
            failed_sources.append(
                {
                    "source_id": s_id,
                    "title": title,
                    "category": cat,
                    "url": url,
                    "error": str(e),
                }
            )

    client.close()

    # Save source_manifest.json
    manifest_path = MANIFESTS_DIR / "source_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest_records, f, ensure_ascii=False, indent=2)
    print(f"\nSUCCESS: Saved {len(manifest_records)} valid records to {manifest_path.resolve()}")

    if failed_sources:
        print(f"\nFailed sources count: {len(failed_sources)}")
        for fs in failed_sources:
            print(f"  - {fs['source_id']}: {fs['title']} ({fs['error']})")


if __name__ == "__main__":
    main()

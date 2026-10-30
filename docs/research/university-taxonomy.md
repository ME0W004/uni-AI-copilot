# University Knowledge Taxonomy

> [!NOTE]
> **Status: Provisional Baseline**
> This taxonomy represents a structured preliminary framework modeled on Iranian higher education standards (Ministry of Science, Research and Technology). It will be refined and calibrated during Milestone B upon direct inspection of actual university documents.

---

## 1. Top-Level Taxonomy Categories

| Category Slug | Category Name (Persian) | Category Name (English) | Scope & Typical Contents |
|---|---|---|---|
| `education` | امور آموزشی و تحصیلات تکمیلی | Education & Academic Affairs | Academic calendars, curriculum requirements, credit limits, grading scales, conditional status (مشروطی), leaves of absence, graduation clearances. |
| `student_affairs` | امور دانشجویی و رفاهی | Student Affairs & Welfare | Dormitory allocations, student loan funds (صندوق رفاه), cafeteria services, student insurance, disciplinary committee bylaws. |
| `research` | پژوهش و فناوری | Research & Graduate Studies | Thesis proposal approvals, defense requirements, publication ethics, research grant subsidies, laboratory safety protocols. |
| `regulations` | قوانین، آیین‌نامه‌ها و اساسنامه‌ها | General Regulations & Bylaws | University general charters, board of trustees decisions, ministry circulars, administrative bylaws. |
| `university` | معرفی دانشگاه و ساختار سازمانی | University Administration | Institutional hierarchy, presidency, chancellors, directory of central offices, campus maps. |
| `faculties` | دانشکده‌ها و گروه‌های آموزشی | Faculties & Departments | Faculty-specific bylaws, department chair registries, laboratory guides, specialized program requirements. |
| `forms` | فرم‌ها و الگوهای اداری | Forms & Templates | Official blank forms for course drop/add, thesis submission, degree clearance, physical education waivers. |
| `announcements` | اطلاعیه‌ها و بخشنامه‌ها | Announcements & Circulars | Time-sensitive circulars, exam schedules, registration deadlines, holiday closures. |

---

## 2. Granular Sub-Category Hierarchy

### 2.1. Education (`education`)
- `education/bachelor`: Regulations specific to undergraduate degree programs (کارشناسی پیوسته و ناپیوسته).
- `education/master`: Regulations specific to Master's programs (کارشناسی ارشد).
- `education/phd`: Regulations specific to Doctoral programs (دکتری تخصصی).
- `education/registration`: Enrollment, tuition schedules, add/drop windows (حذف و اضافه), course prerequisites.
- `education/exams`: Examination rules, medical absence procedures, re-grading appeals.

### 2.2. Student Affairs (`student_affairs`)
- `student_affairs/dormitory`: Housing policies, registration schedules, curfew and disciplinary rules.
- `student_affairs/loans`: Student welfare fund loans (وام‌های دانشجویی), repayment terms, bank guarantees.
- `student_affairs/disciplinary`: Disciplinary council bylaws (آیین‌نامه انضباطی دانشجویان), rights of appeal.

### 2.3. Research (`research`)
- `research/thesis`: Thesis/dissertation formatting templates, proposal defense deadlines, external examiner rules.
- `research/grants`: Faculty and student research publication incentives, conference travel funding.

---

## 3. Classification Calibration Rules

1. **Hierarchy Rule**: If a document spans multiple categories (e.g., a form regarding a student loan), prioritize the functional category (`student_affairs`) and tag the format as `forms`.
2. **Version Precedence**: When multiple revisions exist, retain the same category path but distinguish via the `version` and `effective_date` fields in the `SourceRecord`.
3. **Refinement Protocol**: If an inspected university has an atypical administrative organizational structure, update this document and record the rationale in the acquisition notes.

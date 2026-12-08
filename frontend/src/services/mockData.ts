export const PREDEFINED_SCENARIOS = [
  {
    id: 'scenario_academic_calendar',
    tag: 'تقویم آموزشی',
    query: 'حذف و اضافه نیمسال اول در چه روزهایی انجام می‌شود؟',
  },
  {
    id: 'scenario_electronic_clearance',
    tag: 'تسویه حساب',
    query: 'مراحل تسویه حساب اینترنتی دانشجویان و دریافت گواهی موقت چیست؟',
  },
  {
    id: 'scenario_disciplinary_rights',
    tag: 'آیین‌نامه‌ها',
    query: 'تخلفات انضباطی دانشجویان در چه مرجعی بررسی می‌شود؟',
  },
  {
    id: 'scenario_phd_english',
    tag: 'اطلاعیه‌ها',
    query: 'شرایط آزمون بسندگی زبان انگلیسی دکتری چیست؟',
  },
];

export const CATEGORY_FILTERS = [
  { id: null, label: 'همه اسناد' },
  { id: 'education', label: 'آموزشی' },
  { id: 'regulations', label: 'آیین‌نامه‌ها' },
  { id: 'student_affairs', label: 'دانشجویی' },
  { id: 'faculties', label: 'دانشکده‌ها' },
  { id: 'forms', label: 'فرم‌ها' },
  { id: 'announcements', label: 'اطلاعیه‌ها' },
  { id: 'university', label: 'دانشگاه' },
  { id: 'research', label: 'پژوهش' },
] as const;

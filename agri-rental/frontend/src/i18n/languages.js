export const LANGUAGES = [
  { code: "en", native: "English", font: null, dir: "ltr" },
  { code: "as", native: "অসমীয়া", font: "Noto+Sans+Bengali", dir: "ltr" },
  { code: "bn", native: "বাংলা", font: "Noto+Sans+Bengali", dir: "ltr" },
  { code: "brx", native: "बड़ो", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "doi", native: "डोगरी", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "gu", native: "ગુજરાતી", font: "Noto+Sans+Gujarati", dir: "ltr" },
  { code: "hi", native: "हिन्दी", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "kn", native: "ಕನ್ನಡ", font: "Noto+Sans+Kannada", dir: "ltr" },
  { code: "ks", native: "کٲشُر", font: "Noto+Nastaliq+Urdu", dir: "rtl" },
  { code: "kok", native: "कोंकणी", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "mai", native: "मैथिली", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "ml", native: "മലയാളം", font: "Noto+Sans+Malayalam", dir: "ltr" },
  { code: "mni", native: "মৈতৈলোন্", font: "Noto+Sans+Meetei+Mayek", dir: "ltr" },
  { code: "mr", native: "मराठी", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "ne", native: "नेपाली", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "or", native: "ଓଡ଼ିଆ", font: "Noto+Sans+Oriya", dir: "ltr" },
  { code: "pa", native: "ਪੰਜਾਬੀ", font: "Noto+Sans+Gurmukhi", dir: "ltr" },
  { code: "sa", native: "संस्कृतम्", font: "Noto+Sans+Devanagari", dir: "ltr" },
  { code: "sat", native: "ᱥᱟᱱᱛᱟᱲᱤ", font: "Noto+Sans+Ol+Chiki", dir: "ltr" },
  { code: "sd", native: "سنڌي", font: "Noto+Naskh+Arabic", dir: "rtl" },
  { code: "ta", native: "தமிழ்", font: "Noto+Sans+Tamil", dir: "ltr" },
  { code: "te", native: "తెలుగు", font: "Noto+Sans+Telugu", dir: "ltr" },
  { code: "ur", native: "اردو", font: "Noto+Nastaliq+Urdu", dir: "rtl" },
];

export const RTL_CODES = new Set(["ur", "ks", "sd"]);

export function loadScriptFont(code) {
  const lang = LANGUAGES.find((l) => l.code === code);
  if (!lang?.font || typeof document === "undefined") return;
  const id = `dh-font-${lang.font}`;
  if (document.getElementById(id)) return;
  const link = document.createElement("link");
  link.id = id;
  link.rel = "stylesheet";
  link.href = `https://fonts.googleapis.com/css2?family=${lang.font}:wght@400;500;600;700&display=swap`;
  document.head.appendChild(link);
}

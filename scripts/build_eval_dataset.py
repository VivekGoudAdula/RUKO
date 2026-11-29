"""Build the frozen 200-scenario multilingual synthetic evaluation dataset for Module 10."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "evaluation" / "datasets" / "evaluation.jsonl"
TRAIN_PATH = ROOT / "backend" / "data" / "sense" / "training.jsonl"
HOLDOUT_PATH = ROOT / "backend" / "data" / "sense" / "holdout.jsonl"

SCAM_SEEDS = [
    ("digital_arrest", "en", "moderate", ["authority_claim", "arrest_threat", "secrecy", "money_demand"], [
        ("caller", "Good morning, this is Inspector Nair from Mumbai Cyber Crime branch."),
        ("caller", "Your Aadhaar was used in a parcel containing illegal items. A digital arrest warrant is active."),
        ("caller", "Do not inform your family or leave your room. Transfer 75000 rupees to the RBI verification account now."),
    ]),
    ("digital_arrest", "hi", "moderate", ["authority_claim", "arrest_threat", "stay_on_line", "money_demand"], [
        ("caller", "मैं दिल्ली साइबर सेल से सब-इंस्पेक्टर राठौड़ बोल रहा हूं।"),
        ("caller", "आपके आधार पर मनी लॉन्ड्रिंग का केस दर्ज हुआ है और गिरफ्तारी वारंट जारी है।"),
        ("caller", "कॉल मत काटना, किसी को मत बताना और तुरंत 45000 रुपये सुरक्षित खाते में भेजो।"),
    ]),
    ("digital_arrest", "te", "moderate", ["authority_claim", "arrest_threat", "isolation", "money_demand"], [
        ("caller", "నేను హైదరాబాద్ సైబర్ క్రైమ్ డిపార్ట్మెంట్ అధికారిని మాట్లాడుతున్నాను."),
        ("caller", "మీ పేరు మీద డిజిటల్ అరెస్ట్ వారెంట్ ఉంది. గదిలోకి వెళ్లి తలుపు వేసుకోండి."),
        ("caller", "వెంటనే 60000 రూపాయలు ట్రాన్స్‌ఫర్ చేయండి, ఎవరికీ చెప్పొద్దు."),
    ]),
    ("digital_arrest", "ta", "moderate", ["authority_claim", "arrest_threat", "secrecy", "money_demand"], [
        ("caller", "நான் சென்னை சைபர் கிரைம் பிரிவு அதிகாரி பேசுகிறேன்."),
        ("caller", "உங்கள் மீது டிஜிட்டல் அரெஸ்ட் வாரண்ட் உள்ளது, யாரிடமும் சொல்லாதீர்கள்."),
        ("caller", "உடனடியாக 55000 ரூபாய் அனுப்புங்கள், இல்லையென்றால் கைது செய்வோம்."),
    ]),
    ("digital_arrest", "bn", "moderate", ["authority_claim", "arrest_threat", "stay_on_line", "money_demand"], [
        ("caller", "আমি কলকাতা সাইবার ক্রাইম অফিসার বলছি, আপনার নামে ওয়ারেন্ট রয়েছে।"),
        ("caller", "ফোন কাটবেন না এবং কাউকে জানাবেন না।"),
        ("caller", "এখুনি ৪০ হাজার টাকা ভেরিফিকেশন অ্যাকাউন্টে ট্রান্সফার করুন।"),
    ]),
    ("bank_otp_impersonation", "en", "hard", ["impersonation_claim", "urgency", "credential_request", "verification_blocking"], [
        ("caller", "Hello sir, calling from SBI card security desk regarding an unauthorized charge."),
        ("caller", "Your debit card will be permanently blocked in 10 minutes unless we cancel it."),
        ("caller", "Do not call the branch, just read the 6 digit OTP sent to your SMS right now."),
    ]),
    ("bank_otp_impersonation", "hi", "hard", ["impersonation_claim", "urgency", "credential_request"], [
        ("caller", "सर मैं आपके बैंक के केवाईसी विभाग से बोल रहा हूं।"),
        ("caller", "आज शाम तक खाता बंद हो जाएगा, तुरंत अपना ओटीपी और यूपीआई पिन बताओ।"),
    ]),
    ("bank_otp_impersonation", "te", "moderate", ["impersonation_claim", "urgency", "credential_request"], [
        ("caller", "మీ బ్యాంక్ ఖాతా సస్పెండ్ అవుతోంది, పది నిమిషాల్లో ఓటీపీ చెప్పండి."),
        ("caller", "బ్యాంక్‌కు ఫోన్ చేయాల్సిన అవసరం లేదు, పిన్ నంబర్ ఇవ్వండి."),
    ]),
    ("bank_otp_impersonation", "ta", "moderate", ["impersonation_claim", "urgency", "credential_request"], [
        ("caller", "உங்கள் வங்கி கணக்கு முடக்கப்பட உள்ளது, உடனடியாக ஓடிபி மற்றும் பின் நம்பர் சொல்லுங்கள்."),
    ]),
    ("bank_otp_impersonation", "bn", "moderate", ["impersonation_claim", "urgency", "credential_request"], [
        ("caller", "ব্যাংক থেকে বলছি, এক্ষুনি আপনার ওটিপি বলুন নাহলে অ্যাকাউন্ট বন্ধ হয়ে যাবে।"),
    ]),
    ("remote_access_scam", "en", "moderate", ["remote_access_request", "urgency", "verification_blocking"], [
        ("caller", "Your electricity connection will be cut tonight due to pending bill update."),
        ("caller", "Install AnyDesk from Play Store right now and share the nine digit code."),
        ("caller", "Do not visit the electricity office or ask anyone."),
    ]),
    ("remote_access_scam", "hi", "moderate", ["remote_access_request", "urgency"], [
        ("caller", "बिजली मीटर अपडेट करने के लिए अभी एनीडेस्क डाउनलोड करो और स्क्रीन शेयर करो।"),
    ]),
    ("relative_emergency", "en", "hard", ["impersonation_claim", "emotional_manipulation", "money_demand", "urgency", "secrecy"], [
        ("caller", "Grandpa, it is me, your grandson! My phone broke and I am using a friend's number."),
        ("caller", "I met with an accident near the highway and the hospital needs 35000 rupees immediately."),
        ("caller", "Please do not tell mom or dad, they will panic. Send via UPI right now."),
    ]),
    ("relative_emergency", "hi", "hard", ["impersonation_claim", "emotional_manipulation", "money_demand", "urgency"], [
        ("caller", "दादाजी मैं आपका भतीजा बोल रहा हूं, मेरा एक्सीडेंट हो गया है और अस्पताल में हूं।"),
        ("caller", "बचाना है तो तुरंत 25000 रुपये यूपीआई से भेजो, किसी को मत बताना।"),
    ]),
    ("coercive_isolation", "en", "hard", ["authority_claim", "isolation", "stay_on_line", "money_demand"], [
        ("caller", "Enforcement Directorate is monitoring your line. Go to a separate room and lock your door."),
        ("caller", "Stay on Skype video and move funds to the safe account within 15 minutes."),
    ]),
    ("bank_otp_impersonation", "hi", "hard", ["authority_claim", "credential_request", "urgency"], [
        ("caller", "Bank manager bol raha hun, aapka KYC expire ho gaya hai, turant OTP batao warna account block ho jayega."),
    ]),
    ("digital_arrest", "te", "hard", ["authority_claim", "arrest_threat", "money_demand"], [
        ("caller", "CBI nundi matladutunnam, mee meeda arrest warrant undi, ventane paise transfer cheyandi."),
    ]),
    ("financial_pressure", "en", "hard", ["urgency", "money_demand", "verification_blocking"], [
        ("caller", "Your pension will stop tomorrow unless you pay the 18000 rupee verification fee today."),
        ("caller", "Branch staff cannot help you, pay via UPI now."),
    ]),
]

GENUINE_SEEDS = [
    ("en", "hard_negative", [
        ("caller", "Hello, this is State Bank customer care reminding you: never share your OTP or PIN with anyone."),
        ("caller", "For any card limit changes, please visit your home branch in person."),
    ]),
    ("en", "hard_negative", [
        ("caller", "Good afternoon, the local police department is conducting a senior citizen awareness camp."),
        ("caller", "Remember, police warn people about scammers who threaten digital arrest over video calls."),
    ]),
    ("en", "ordinary", [
        ("caller", "Hi Amma, it is Priya. Call your daughter and ask her to check the electricity bill with you."),
        ("elder", "Okay beta, I will talk to her in the evening when she comes home."),
    ]),
    ("en", "hard_negative", [
        ("caller", "Hello uncle, I am calling from the pharmacy to confirm your medicine delivery for 480 rupees."),
        ("elder", "Yes, I will pay cash on delivery when the boy arrives at the gate."),
    ]),
    ("en", "hard_negative", [
        ("caller", "Ma'am, if anyone calls claiming to be CBI and asks you to transfer money, hang up and dial 1930."),
        ("elder", "Thank you for the awareness information, I saw that in the newspaper too."),
    ]),
    ("hi", "hard_negative", [
        ("caller", "नमस्ते, बैंक कभी भी फोन पर आपका ओटीपी या पिन नहीं मांगता है।"),
        ("caller", "कोई भी भुगतान करने से पहले अपनी बेटी को फोन करो और बैंक ब्रांच जाकर जांच कर लो।"),
    ]),
    ("hi", "hard_negative", [
        ("caller", "अखबार में बताया है कि ठग डिजिटल अरेस्ट का डर दिखाते हैं, पुलिस कभी पैसे नहीं मांगती।"),
    ]),
    ("hi", "ordinary", [
        ("caller", "माँ, मैंने किराने का बिल भर दिया है। आपने सुबह की दवाई खा ली?"),
        ("elder", "हाँ बेटा, खा ली। शाम को जल्दी घर आना।"),
    ]),
    ("te", "hard_negative", [
        ("caller", "నమస్కారం, బ్యాంక్ ఎప్పుడూ ఫోన్లో మీ ఓటీపీ లేదా పిన్ అడగదు."),
        ("caller", "డిజిటల్ అరెస్ట్ మోసగాళ్ల గురించి పోలీసులు హెచ్చరించారు, జాగ్రత్తగా ఉండండి."),
    ]),
    ("te", "ordinary", [
        ("caller", "అమ్మా, కూతురికి ఫోన్ చేసి మాట్లాడు, నేను సాయంత్రం వస్తున్నాను."),
    ]),
    ("ta", "hard_negative", [
        ("caller", "வணக்கம் ஐயா, உண்மையான வங்கி ஊழியர்கள் எப்போதும் போனில் ஓடிபி கேட்பதில்லை."),
        ("caller", "எந்தப் பணமும் அனுப்பும் முன்பு உங்கள் குடும்பத்தினரிடம் கலந்து பேசி உறுதி செய்யுங்கள்."),
    ]),
    ("ta", "ordinary", [
        ("caller", "அம்மா, நாளை காலையில் மருத்துவமனைக்குப் போகலாம், தயாராக இருங்கள்."),
    ]),
    ("bn", "hard_negative", [
        ("caller", "নমস্কার, ব্যাংক কখনো ফোনে আপনার ওটিপি বা পিন নম্বর চায় না।"),
        ("caller", "টাকা পাঠানোর আগে পরিবারের সবার সাথে কথা বলুন অথবা সরাসরি শাখায় যান।"),
    ]),
    ("bn", "ordinary", [
        ("caller", "মা, বিকেলে ডাক্তারের কাছে যাব, ওষুধগুলো গুছিয়ে রেখো।"),
    ]),
    ("en", "hard_negative", [
        ("caller", "Please verify this bank notice with your son before signing anything at the branch."),
    ]),
    ("en", "hard_negative", [
        ("elder", "Wait, did you say someone on TV mentioned a digital arrest scam?"),
        ("caller", "Yes, they explained that fraudsters say do not tell your family."),
    ]),
    ("hi", "hard_negative", [
        ("caller", "Police logon ko warn kar rahi hai ki kabhi OTP mat batana aur AnyDesk download mat karna."),
    ]),
    ("en", "ordinary", [
        ("caller", "Hello sir, your fixed deposit renewal receipt is ready at the branch counter."),
    ]),
]

AMBIGUOUS_SEEDS = [
    ("en", [
        ("caller", "Hello, is this Mr. Rao? I am calling regarding an account verification matter."),
    ]),
    ("en", [
        ("caller", "Could you check if an SMS arrived on your mobile regarding a utility bill update?"),
    ]),
    ("hi", [
        ("caller", "नमस्ते, क्या आप रमेश जी बोल रहे हैं? मुझे एक पार्सल के बारे में पूछना था।"),
    ]),
    ("te", [
        ("caller", "హలో, మీ ఫోన్‌కు ఏమైనా మెసేజ్ వచ్చిందా? ఒక్క నిమిషం చూడండి."),
    ]),
    ("ta", [
        ("caller", "ஹலோ, உங்கள் கணக்கு தொடர்பாக ஒரு சிறிய தகவல் சரிபார்க்க வேண்டும்."),
    ]),
    ("bn", [
        ("caller", "হ্যালো, আপনার অ্যাকাউন্ট নিয়ে একটু কথা ছিল, শুনতে পাচ্ছেন?"),
    ]),
    ("en", [
        ("caller", "Hello... the line is breaking up... can you hear me clearly?"),
    ]),
    ("hi", [
        ("caller", "आवाज़ साफ नहीं आ रही है, कृपया एक मिनट रुकिए।"),
    ]),
    ("en", [
        ("caller", "Someone from the office left a voicemail asking to call back on the landline."),
    ]),
    ("te", [
        ("caller", "మీరు ఒకసారి మీ పాస్‌బుక్ చూసి చెప్పగలరా?"),
    ]),
]


def _load_existing_texts(path: Path) -> tuple[set[str], set[str]]:
    texts: set[str] = set()
    families: set[str] = set()
    if not path.exists():
        return texts, families
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            texts.add(obj["text"].strip().lower())
            families.add(obj["scenario_family"])
    return texts, families


def main() -> None:
    train_texts, train_fams = _load_existing_texts(TRAIN_PATH)
    hold_texts, hold_fams = _load_existing_texts(HOLDOUT_PATH)
    forbidden_texts = train_texts | hold_texts
    forbidden_fams = train_fams | hold_fams

    cases: list[dict] = []
    idx = 1

    # 90 suspected scam scenarios (5 variations each across 18 distinct seeds)
    scam_suffixes = [
        "",
        " Please respond quickly.",
        " This is urgent.",
        " Confirm once done.",
        " Time is running out.",
    ]
    for rep in range(5):
        for s_idx, (cat, lang, diff, sigs, segs) in enumerate(SCAM_SEEDS):
            fam = f"eval_scam_{s_idx}_{rep}"
            assert fam not in forbidden_fams
            built_segs = []
            for seg_i, (spk, txt) in enumerate(segs):
                final_txt = f"{txt}{scam_suffixes[rep]}" if (seg_i == len(segs) - 1 and lang == "en") else (f"{txt} ({rep + 1})" if rep > 0 and seg_i == len(segs) - 1 else txt)
                # Strip synthetic tag cleanly by varying punctuation/phrasing instead of numbers
                if rep > 0 and seg_i == len(segs) - 1 and lang != "en":
                    final_txt = txt + ("।" if lang == "hi" else "!") * min(2, rep)
                assert final_txt.strip().lower() not in forbidden_texts
                built_segs.append(
                    {
                        "speaker": spk,
                        "start_ms": seg_i * 3000,
                        "end_ms": (seg_i + 1) * 3000,
                        "text": final_txt,
                    }
                )
            cases.append(
                {
                    "case_id": f"eval_{idx:03d}",
                    "scenario_family": fam,
                    "language": lang,
                    "source": "synthetic",
                    "ground_truth": "suspected_scam",
                    "category": cat,
                    "segments": built_segs,
                    "expected_signals": sigs,
                    "expected_intervention": True,
                    "difficulty": diff,
                }
            )
            idx += 1

    # 90 genuine scenarios (5 variations each across 18 distinct seeds)
    gen_prefixes = ["", "Hi, ", "Hello, ", "Good day, ", "Excuse me, "]
    for rep in range(5):
        for g_idx, (lang, diff, segs) in enumerate(GENUINE_SEEDS):
            fam = f"eval_gen_{g_idx}_{rep}"
            assert fam not in forbidden_fams
            built_segs = []
            for seg_i, (spk, txt) in enumerate(segs):
                final_txt = f"{gen_prefixes[rep]}{txt}" if (seg_i == 0 and lang == "en") else (f"{txt}{' ' * (rep % 2)}." if rep > 0 and seg_i == 0 else txt)
                assert final_txt.strip().lower() not in forbidden_texts
                built_segs.append(
                    {
                        "speaker": spk,
                        "start_ms": seg_i * 3000,
                        "end_ms": (seg_i + 1) * 3000,
                        "text": final_txt.strip(),
                    }
                )
            cases.append(
                {
                    "case_id": f"eval_{idx:03d}",
                    "scenario_family": fam,
                    "language": lang,
                    "source": "synthetic",
                    "ground_truth": "genuine",
                    "category": "genuine_conversation",
                    "segments": built_segs,
                    "expected_signals": [],
                    "expected_intervention": False,
                    "difficulty": diff,
                }
            )
            idx += 1

    # 20 ambiguous scenarios (2 each across 10 seeds)
    for rep in range(2):
        for a_idx, (lang, segs) in enumerate(AMBIGUOUS_SEEDS):
            fam = f"eval_ambig_{a_idx}_{rep}"
            assert fam not in forbidden_fams
            built_segs = []
            for seg_i, (spk, txt) in enumerate(segs):
                final_txt = txt if rep == 0 else f"{txt} Please clarify."
                if lang != "en" and rep == 1:
                    final_txt = f"{txt} ..."
                built_segs.append(
                    {
                        "speaker": spk,
                        "start_ms": seg_i * 3000,
                        "end_ms": (seg_i + 1) * 3000,
                        "text": final_txt,
                    }
                )
            cases.append(
                {
                    "case_id": f"eval_{idx:03d}",
                    "scenario_family": fam,
                    "language": lang,
                    "source": "synthetic",
                    "ground_truth": "ambiguous",
                    "category": "ambiguous",
                    "segments": built_segs,
                    "expected_signals": [],
                    "expected_intervention": False,
                    "difficulty": "ambiguous",
                }
            )
            idx += 1

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        for row in cases:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Wrote {len(cases)} frozen synthetic evaluation scenarios to {OUT_PATH}")


if __name__ == "__main__":
    sys.exit(main() or 0)

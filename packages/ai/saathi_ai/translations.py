"""Saathi's set replies in each language, one paragraph each.

Used by translate.py so these need no Gemini request. If a set reply changes in the bot,
change it here too; until then it is translated by Gemini.
"""

TRANSLATIONS: dict[str, dict[str, str]] = {
    "शुरू का सामान खरीदने में कुल कितने रुपये लगेंगे? पूछकर भी बता सकती हैं।": {
        "en": "How much will it cost in total to buy your first supplies? You can also ask around and tell me later.",
        "hinglish": "Shuru ka saaman khareedne mein kul kitne rupaye lagenge? Poochkar bhi bata sakti hain.",
    },
    "एक चीज़ या पैकेट बनाने में कितने रुपये लगेंगे?": {
        "en": "How much will it cost to make one item or packet?",
        "hinglish": "Ek cheez ya packet banane mein kitne rupaye lagenge?",
    },
    "सिर्फ़ एक रकम बताइए, जैसे 500। बंद करने के लिए cancel लिखिए।": {
        "en": "Please provide just one amount, like 500. Type cancel to stop.",
        "hinglish": "Sirf ek rakam bataiye, jaise 500. Band karne ke liye cancel likhiye.",
    },
    "आप क्या बनाना या बेचना चाहती हैं?": {
        "en": "What do you want to make or sell?",
        "hinglish": "Aap kya banana ya bechna chahti hain?",
    },
    "किस गाँव या शहर में?": {
        "en": "In which village or city?",
        "hinglish": "Kis gaon ya shahar mein?",
    },
    "शुरू करने के लिए आपके पास कितने पैसे हैं?": {
        "en": "How much money do you have to start?",
        "hinglish": "Shuru karne ke liye aapke paas kitne paise hain?",
    },
    "आपको कौन सा काम आता है, और कौन सा सामान पहले से है?": {
        "en": "What skills do you have, and what supplies do you already have?",
        "hinglish": "Aapko kaun sa kaam aata hai, aur kaun sa saaman pehle se hai?",
    },
    "आप एक कितने में बेचेंगी?": {
        "en": "For how much will you sell one?",
        "hinglish": "Aap ek kitne mein bechengi?",
    },
    "ठीक है, प्लान यहीं रोक दिया। जब मन हो फिर बताइए।": {
        "en": "Okay, the plan has been stopped here. Let me know whenever you want.",
        "hinglish": "Theek hai, plan yahin rok diya. Jab mann ho phir bataiye.",
    },
    "ये आपके पैसों से ज़्यादा है, इसलिए कम सामान से शुरू कीजिए।": {
        "en": "This is more than your budget, so please start with fewer supplies.",
        "hinglish": "Ye aapke paison se zyada hai, isliye kam saaman se shuru kijiye.",
    },
    "आवाज़ साफ़ नहीं आई। एक बार फिर बोलिए?": {
        "en": "The audio was not clear. Could you please say it again?",
        "hinglish": "Awaaz saaf nahi aayi. Ek baar phir boliye?",
    },
    "अभी जवाब देने में दिक्कत हो रही है। थोड़ी देर बाद फिर भेजिए।": {
        "en": "I am having trouble responding right now. Please send it again after some time.",
        "hinglish": "Abhi jawab dene mein dikkat ho rahi hai. Thodi der baad phir bhejiye.",
    },
    "ठीक है। आज की बिक्री या खर्च बताइए।": {
        "en": "Okay. Please tell me today's sales or expenses.",
        "hinglish": "Theek hai. Aaj ki bikri ya kharch bataiye.",
    },
    "Main aapko mentor se connect karne mein madad kar sakti hoon.": {
        "hi": "मैं आपको mentor से connect करने में मदद कर सकती हूँ।",
        "en": "I can help you connect with a mentor.",
    },
    "Kya aap mentor se madad lena chahte hain?\n1. Haan\n2. Nahi": {
        "hi": "क्या आप mentor से मदद लेना चाहते हैं?\n1. हाँ\n2. नहीं",
        "en": "Would you like help from a mentor?\n1. Yes\n2. No",
    },
    "Kripya valid option select karein.\n1. Haan\n2. Nahi": {
        "hi": "कृपया valid option select करें।\n1. हाँ\n2. नहीं",
        "en": "Please select a valid option.\n1. Yes\n2. No",
    },
    "Band karne ke liye cancel likhein.": {
        "hi": "बंद करने के लिए cancel लिखें।",
        "en": "Type cancel to stop.",
    },
    "Mentor request cancel kar di gayi hai.": {
        "hi": "मेंटर रिक्वेस्ट cancel कर दी गई है।",
        "en": "The mentor request has been cancelled.",
    },
    "Theek hai. Mentor request band kar di gayi hai.": {
        "hi": "ठीक है। Mentor request बंद कर दी गई है।",
        "en": "Okay. The mentor request has been stopped.",
    },
    "Mentor ko aapka pehla naam, business, location aur business-related zarurat batayi jayegi.": {
        "hi": "मेंटर को आपका पहला नाम, बिज़नेस, लोकेशन और बिज़नेस से जुड़ी ज़रूरत बताई जाएगी।",
        "en": "The mentor will be told your first name, business, location, and business-related needs.",
    },
    "Kya aap permission dete hain?\n1. Haan\n2. Nahi": {
        "hi": "क्या आप permission देते हैं?\n1. हाँ\n2. नहीं",
        "en": "Do you give permission?\n1. Yes\n2. No",
    },
    "Aapki permission ke bina koi handoff nahi banaya jayega.": {
        "hi": "आपकी permission के बिना कोई handoff नहीं बनाया जाएगा।",
        "en": "No handoff will be created without your permission.",
    },
    "Kya aap business ledger ka summary share karne ki permission dete hain?": {
        "hi": "क्या आप बिज़नेस लेजर का समरी शेयर करने की अनुमति देते हैं?",
        "en": "Do you give permission to share the business ledger summary?",
    },
    "Yeh optional hai.\n1. Haan\n2. Nahi": {
        "hi": "यह optional है।\n1. हाँ\n2. नहीं",
        "en": "This is optional.\n1. Yes\n2. No",
    },
    "Kripya request dobara shuru karein.": {
        "hi": "कृपया request दोबारा शुरू करें।",
        "en": "Please start the request again.",
    },
    "Mentor profile integration abhi available nahi hai. Koi request submit nahi hui hai.": {
        "hi": "मेंटर प्रोफाइल इंटीग्रेशन अभी उपलब्ध नहीं है। कोई रिक्वेस्ट सबमिट नहीं हुई है।",
        "en": "Mentor profile integration is not available right now. No request has been submitted.",
    },
    "Founder profile available nahi hai. Koi request submit nahi hui hai.": {
        "hi": "फाउंडर प्रोफाइल उपलब्ध नहीं है। कोई रिक्वेस्ट सबमिट नहीं हुई है।",
        "en": "Founder profile is not available. No request has been submitted.",
    },
    "Ledger data is request mein include nahi kiya gaya hai.": {
        "hi": "लेजर डेटा इस रिक्वेस्ट में शामिल नहीं किया गया है।",
        "en": "Ledger data is not included in this request.",
    },
    "Summary taiyar nahi ho saki. Koi request submit nahi hui hai.": {
        "hi": "Summary तैयार नहीं हो सकी। कोई request submit नहीं हुई है।",
        "en": "Summary could not be prepared. No request has been submitted.",
    },
    "Kripya valid option select karein.": {
        "hi": "कृपया सही विकल्प चुनें।",
        "en": "Please select a valid option.",
    },
    "Summary approve ho gayi hai. Submission abhi available nahi hai.": {
        "hi": "समरी अप्रूव हो गई है। सबमिशन अभी उपलब्ध नहीं है।",
        "en": "Summary has been approved. Submission is not available right now.",
    },
    "Mentor request submit ho gayi hai.": {
        "hi": "मेंटर रिक्वेस्ट सबमिट हो गई है।",
        "en": "Mentor request has been submitted.",
    },
    "Mentor request ka submission confirm nahi ho saka.": {
        "hi": "मेंटर रिक्वेस्ट का सबमिशन कन्फर्म नहीं हो सका।",
        "en": "Mentor request submission could not be confirmed.",
    },
    "Status dekhne ke liye \"mentor status\" likhein.\nRequest wapas lene ke liye \"mentor cancel\" likhein.": {
        "hi": "स्टेटस देखने के लिए \"mentor status\" लिखें।\nरिक्वेस्ट वापस लेने के लिए \"mentor cancel\" लिखें।",
        "en": "To check the status, type \"mentor status\".\nTo withdraw the request, type \"mentor cancel\".",
    },
    "Aapki koi mentor request nahi hai. Mentor se madad ke liye \"mentor\" likhein.": {
        "hi": "आपकी कोई mentor request नहीं है। Mentor से मदद के लिए \"mentor\" लिखें।",
        "en": "You do not have a mentor request. For help from a mentor, type \"mentor\".",
    },
    "Aapki mentor request wapas le li gayi hai. Ab mentor ise nahi dekh sakte.": {
        "hi": "आपकी mentor request वापस ले ली गई है। अब mentor इसे नहीं देख सकते।",
        "en": "Your mentor request has been withdrawn. Mentors can no longer see it.",
    },
    "Aapki mentor request bheji ja chuki hai. Mentor ke jawab ka intezaar hai.": {
        "hi": "आपकी mentor request भेजी जा चुकी है। Mentor के जवाब का इंतज़ार है।",
        "en": "Your mentor request has been sent. Waiting for mentor's reply.",
    },
    "Aapki mentor request accept ho gayi hai.": {
        "hi": "आपकी मेंटर रिक्वेस्ट स्वीकार कर ली गई है।",
        "en": "Your mentor request has been accepted.",
    },
    "Mentor abhi madad nahi kar paayenge. Dobara request karne ke liye \"mentor\" likhein.": {
        "hi": "मेंटोर अभी मदद नहीं कर पाएंगे। दोबारा रिक्वेस्ट करने के लिए \"mentor\" लिखें।",
        "en": "The mentor will not be able to help right now. To request again, type \"mentor\".",
    },
    "Aapki mentor request poori ho chuki hai. Nayi request ke liye \"mentor\" likhein.": {
        "hi": "आपकी मेंटोर रिक्वेस्ट पूरी हो चुकी है। नई रिक्वेस्ट के लिए \"mentor\" लिखें।",
        "en": "Your mentor request is completed. For a new request, type \"mentor\".",
    },
    "Aapko kis cheez mein mentor ki madad chahiye?": {
        "hi": "आपको किस चीज़ में मेंटोर की मदद चाहिए?",
        "en": "What do you need a mentor's help with?",
    },
    "1. Funding ya loan\n2. Business registration\n3. Marketing aur customers\n4. Business planning\n5. Business accounts\n6. Other business help": {
        "hi": "1. फंडिंग या लोन\n2. बिज़नेस रजिस्ट्रेशन\n3. मार्केटिंग और ग्राहक\n4. बिज़नेस प्लानिंग\n5. बिज़नेस अकाउंट्स\n6. बिज़नेस में कोई और मदद",
        "en": "1. Funding or loan\n2. Business registration\n3. Marketing and customers\n4. Business planning\n5. Business accounts\n6. Other business help",
    },
    "Kuch gadbad ho gayi, kripya dobara try karein.": {
        "hi": "कुछ गड़बड़ हो गई, कृपया दोबारा ट्राई करें।",
        "en": "Something went wrong, please try again.",
    },
    "Koi pending transaction nahi mila. Pehle apni sale ya expense batayein.": {
        "hi": "कोई पेंडिंग ट्रांजैक्शन नहीं मिला। पहले अपनी सेल या एक्सपेंस बताएं।",
        "en": "No entry is waiting for a yes. First tell me your sale or expense.",
    },
    "Pehle current conversation complete karein ya cancel likhein.": {
        "hi": "पहले अभी की बातचीत पूरी करें या cancel लिखें।",
        "en": "Please complete the current conversation first or type cancel.",
    },
    "ठीक है, save नहीं किया। दोबारा बताइए।": {
        "en": "Okay, I have not saved it. Please tell me again.",
        "hinglish": "Theek hai, save nahi kiya. Dobara bataiye.",
    },
    "Sorry, I can't read that yet.": {
        "hi": "माफ़ कीजिए, मैं अभी इसे पढ़ नहीं सकती।",
    },
    "Aapki di hui jaankari ke hisaab se ye scheme aapke business ke liye potential match ho sakti hai.": {
        "hi": "आपकी दी हुई जानकारी के हिसाब से ये scheme आपके बिज़नेस के लिए सही हो सकती है।",
        "en": "Based on the information you gave, this scheme could be a potential match for your business.",
    },
    "Yeh preliminary assessment hai. Final eligibility aur approval official authority decide karegi.": {
        "hi": "यह शुरुआती जाँच है। आख़िरी फ़ैसला official authority करेगी।",
        "en": "This is a preliminary assessment. The official authority will decide final eligibility and approval.",
    },
    "Abhi di hui jaankari ke hisaab se aap kuch preliminary requirements poori nahi karte hain.": {
        "hi": "अभी दी हुई जानकारी के हिसाब से आप कुछ शुरुआती शर्तें पूरी नहीं करते हैं।",
        "en": "Based on the information so far, you do not meet some preliminary requirements.",
    },
    "Eligibility confirm karne ke liye additional official checks zaroori hain.": {
        "hi": "एलिजिबिलिटी कन्फर्म करने के लिए अडिशनल ऑफिशियल चेक ज़रूरी हैं।",
        "en": "Additional official checks are necessary to confirm eligibility.",
    },
    "Assessment details:": {
        "hi": "जाँच की जानकारी:",
    },
    "Kuch requirements ko manually verify karna zaroori hai.": {
        "hi": "कुछ रिक्वायरमेंट्स को मैन्युअली वेरीफाई करना ज़रूरी है।",
        "en": "It is necessary to manually verify some requirements.",
    },
    "Kripya scheme ka naam dobara bhejein.": {
        "hi": "कृपया scheme का नाम दोबारा भेजें।",
        "en": "Please send the name of the scheme again.",
    },
    "Abhi verified scheme information available nahi hai. Kripya baad mein dobara try karein.": {
        "hi": "अभी वेरीफाइड scheme इंफॉर्मेशन अवेलेबल नहीं है। कृपया बाद में दोबारा ट्राई करें।",
        "en": "Verified scheme information is not available right now. Please try again later.",
    },
    "Kripya valid scheme number select karein.": {
        "hi": "कृपया वैलिड scheme नंबर सेलेक्ट करें।",
        "en": "Please select a valid scheme number.",
    },
    "Aap kis scheme ke baare mein pehle jaanna chahte hain?": {
        "hi": "आप किस scheme के बारे में पहले जानना चाहते हैं?",
        "en": "Which scheme do you want to know about first?",
    },
    "Scheme conversation band kar di gayi hai.": {
        "hi": "Scheme कन्वर्सेशन बंद कर दी गई है।",
        "en": "The scheme conversation has been closed.",
    },
    "Kripya switch ke baad ek scheme ka naam likhein.": {
        "hi": "कृपया switch के बाद एक scheme का नाम लिखें।",
        "en": "Please type the name of one scheme after the word switch.",
    },
    "Safety reminder: Aadhaar number, PAN number, OTP, passwords ya bank details Saathi ke saath share na karein. Sensitive information sirf official secure portal par dein.": {
        "hi": "सेफ़्टी रिमाइंडर: आधार नंबर, पैन नंबर, ओटीपी, पासवर्ड्स या बैंक डिटेल्स साथी के साथ शेयर न करें। सेंसिटिव इंफॉर्मेशन सिर्फ ऑफिशियल सिक्योर पोर्टल पर दें।",
        "en": "Safety reminder: Do not share Aadhaar number, PAN number, OTP, passwords or bank details with Saathi. Provide sensitive information only on the official secure portal.",
    },
    "Document checklist:": {
        "hi": "डॉक्यूमेंट चेकलिस्ट:",
    },
    "Application steps:": {
        "hi": "ऐप्लिकेशन स्टेप्स:",
    },
    "Detailed document requirements abhi available nahi hain. Official authority se confirm karein.": {
        "hi": "डिटेल्ड डॉक्यूमेंट रिक्वायरमेंट्स अभी अवेलेबल नहीं हैं। ऑफिशियल अथॉरिटी से कन्फर्म करें।",
        "en": "Detailed document requirements are not available right now. Confirm with the official authority.",
    },
    "Additional documents ki zarurat business aur application type par depend kar sakti hai.": {
        "hi": "अडिशनल डॉक्युमेंट्स की ज़रूरत बिज़नेस और ऐप्लिकेशन टाइप पर डिपेंड कर सकती है।",
        "en": "Additional documents may be needed depending on the business and application type.",
    },
    "Detailed application steps abhi available nahi hain. Official source check karein.": {
        "hi": "विस्तृत आवेदन चरण अभी उपलब्ध नहीं हैं। आधिकारिक स्रोत जांचें।",
        "en": "Detailed application steps are not available right now. Check the official source.",
    },
    "Application se pehle current requirements official authority se confirm karein.": {
        "hi": "आवेदन से पहले वर्तमान आवश्यकताएं आधिकारिक प्राधिकरण से कन्फर्म करें।",
        "en": "Confirm current requirements from the official authority before applying.",
    },
    "Yeh guidance approval ki guarantee nahi hai.": {
        "hi": "यह मार्गदर्शन मंजूरी की गारंटी नहीं है।",
        "en": "This guidance is not a guarantee of approval.",
    },
    "Kripya documents ya application select karein.": {
        "hi": "कृपया documents या application में से कोई एक लिखें।",
        "en": "Please type documents or application.",
    },
    "Main aapko sarkari yojanaon ke baare mein guide kar sakti hoon.": {
        "hi": "मैं आपको सरकारी योजनाओं के बारे में गाइड कर सकती हूँ।",
        "en": "I can guide you about government schemes.",
    },
    "Aap kis tarah ka business karte hain?": {
        "hi": "आप किस तरह का बिजनेस करते हैं?",
        "en": "What kind of business do you do?",
    },
    "Main aapki business schemes dhoondhne mein madad kar sakti hoon. Abhi verified scheme information available nahi hai.": {
        "hi": "मैं आपकी बिजनेस schemes ढूंढने में मदद कर सकती हूँ। अभी verified scheme information उपलब्ध नहीं है।",
        "en": "I can help you find business schemes. Verified scheme information is not available right now.",
    },
    "Kripya dobara try karein.": {
        "hi": "कृपया दोबारा ट्राई करें।",
        "en": "Please try again.",
    },
    "Maaf kijiye, jawab samajh nahi aaya. Kripya sahi jaankari dein.": {
        "hi": "माफ कीजिए, जवाब समझ नहीं आया। कृपया सही जानकारी दें।",
        "en": "Sorry, I did not understand the answer. Please provide the correct information.",
    },
    "Aapki umar kitni hai? (Years mein)": {
        "hi": "आपकी उम्र कितनी है? (साल में)",
        "en": "What is your age? (In years)",
    },
    "Aapka business kis state mein hai?": {
        "hi": "आपका बिजनेस किस state में है?",
        "en": "In which state is your business located?",
    },
    "Aap kis tarah ka business karte hain?\n1. Manufacturing\n2. Service\n3. Trading": {
        "hi": "आप किस तरह का बिज़नेस करते हैं?\n1. मैन्युफैक्चरिंग\n2. सर्विस\n3. ट्रेडिंग",
        "en": "What kind of business do you do?\n1. Manufacturing\n2. Service\n3. Trading",
    },
    "Aapke business ka structure kya hai?\n1. Sole proprietorship\n2. Partnership\n3. LLP\n4. Company\n5. Other": {
        "hi": "आपके बिज़नेस का स्ट्रक्चर क्या है?\n1. सोल प्रोप्राइटरशिप\n2. पार्टनरशिप\n3. एलएलपी (LLP)\n4. कंपनी\n5. अन्य",
        "en": "What is your business structure?\n1. Sole proprietorship\n2. Partnership\n3. LLP\n4. Company\n5. Other",
    },
    "Kya aapka business naya hai?\n1. Haan\n2. Nahi": {
        "hi": "क्या आपका बिज़नेस नया है?\n1. हाँ\n2. नहीं",
        "en": "Is your business new?\n1. Yes\n2. No",
    },
    "Aapke business project ki estimated cost kitni hai? (Rupees mein)": {
        "hi": "आपके बिज़नेस प्रोजेक्ट की अनुमानित लागत कितनी है? (रुपये में)",
        "en": "What is the estimated cost of your business project? (In Rupees)",
    },
    "Aapke business ka annual turnover kitna hai? (Rupees mein)": {
        "hi": "आपके बिज़नेस का सालाना टर्नओवर कितना है? (रुपये में)",
        "en": "What is the annual turnover of your business? (in Rupees)",
    },
    "Udyam registration chhote business ka free sarkari certificate hai. Isse loan, subsidy aur sarkari kaam milne mein madad milti hai.": {
        "hi": "उद्यम रजिस्ट्रेशन छोटे बिज़नेस का मुफ़्त सरकारी सर्टिफ़िकेट है। इससे लोन, सब्सिडी और सरकारी काम मिलने में मदद मिलती है।",
        "en": "Udyam registration is a free government certificate for small businesses. It helps you get loans, subsidies and government work.",
    },
    "MUDRA yojana mein chhote business ko bina guarantee ke loan milta hai.": {
        "hi": "मुद्रा योजना में छोटे बिज़नेस को बिना गारंटी के लोन मिलता है।",
        "en": "Under the MUDRA scheme, small businesses get loans without collateral.",
    },
    "PMEGP mein naya business shuru karne ke loan par sarkar subsidy deti hai.": {
        "hi": "PMEGP में नया बिज़नेस शुरू करने के लोन पर सरकार सब्सिडी देती है।",
        "en": "Under PMEGP, the government gives a subsidy on the loan to start a new business.",
    },
    "GST registration se aap bade dukaandaron aur online bech sakti hain.": {
        "hi": "GST रजिस्ट्रेशन से आप बड़े दुकानदारों को और ऑनलाइन बेच सकती हैं।",
        "en": "With GST registration you can sell to bigger shops and online.",
    },
    "Khaane ka saaman bechne ke liye FSSAI registration ya licence zaroori hai.": {
        "hi": "खाने का सामान बेचने के लिए FSSAI रजिस्ट्रेशन या लाइसेंस ज़रूरी है।",
        "en": "You need FSSAI registration or a licence to sell food.",
    },
    "Main kuch chhote sawaal poochungi, taaki pata chale aap eligible hain ya nahi. Andaza bhi chalega.": {
        "hi": "मैं कुछ छोटे सवाल पूछूँगी, ताकि पता चले आप योग्य हैं या नहीं। अंदाज़ा भी चलेगा।",
        "en": "I'll ask a few short questions to see if you're eligible. A rough guess is fine.",
    },
    "Plant, machinery ya equipment mein investment kitna hai? (Rupees mein)": {
        "hi": "प्लांट, मशीनरी या इक्विपमेंट में इन्वेस्टमेंट कितना है? (रुपये में)",
        "en": "What is the investment in plant, machinery or equipment? (in Rupees)",
    },
    "Aapko kitne amount ka loan chahiye? (Rupees mein)": {
        "hi": "आपको कितने रुपये का लोन चाहिए? (रुपये में)",
        "en": "What amount of loan do you need? (in Rupees)",
    },
    "Aapne kaunsi class tak padhai ki hai?\nExample: 8, 10, 12\nFormal schooling nahi hai toh 0 likhein.": {
        "hi": "आपने कौन सी क्लास तक पढ़ाई की है?\nजैसे: 8, 10, 12\nस्कूल नहीं गए हैं तो 0 लिखें।",
        "en": "Up to which class have you studied?\nExample: 8, 10, 12\nIf no formal schooling, write 0.",
    },
    "Kya aapne pehle government subsidy receive ki hai?\n1. Haan\n2. Nahi": {
        "hi": "क्या आपने पहले सरकारी सब्सिडी ली है?\n1. हाँ\n2. नहीं",
        "en": "Have you received government subsidy before?\n1. Yes\n2. No",
    },
    "Kya aapne pehle liya hua MUDRA Tarun loan successfully repay kiya hai?\n1. Haan\n2. Nahi": {
        "hi": "क्या आपने पहले लिया हुआ MUDRA तरुण लोन सफलतापूर्वक चुकाया है?\n1. हाँ\n2. नहीं",
        "en": "Have you successfully repaid the previously taken MUDRA Tarun loan?\n1. Yes\n2. No",
    },
    "Kya aapka business food se related hai?\n1. Haan\n2. Nahi": {
        "hi": "क्या आपका बिज़नेस खाने-पीने (फूड) से संबंधित है?\n1. हाँ\n2. नहीं",
        "en": "Is your business related to food?\n1. Yes\n2. No",
    },
    "Kya aapke paas GST registration hai?\n1. Haan\n2. Nahi": {
        "hi": "क्या आपके पास GST रजिस्ट्रेशन है?\n1. हाँ\n2. नहीं",
        "en": "Do you have GST registration?\n1. Yes\n2. No",
    },
    "Kya aapke paas Udyam registration hai?\n1. Haan\n2. Nahi": {
        "hi": "क्या आपके पास Udyam रजिस्ट्रेशन है?\n1. हाँ\n2. नहीं",
        "en": "Do you have Udyam registration?\n1. Yes\n2. No",
    },
    "Kya aapke paas FSSAI registration ya licence hai?\n1. Haan\n2. Nahi": {
        "hi": "क्या आपके पास FSSAI रजिस्ट्रेशन या लाइसेंस है?\n1. हाँ\n2. नहीं",
        "en": "Do you have FSSAI registration or licence?\n1. Yes\n2. No",
    },
    "Aap kya supply karte hain?\n1. Goods\n2. Services\n3. Dono": {
        "hi": "आप क्या सप्लाई करते हैं?\n1. सामान\n2. सर्विस\n3. दोनों",
        "en": "What do you supply?\n1. Goods\n2. Services\n3. Both",
    },
    "Please select Haan or Nahi": {
        "hi": "कृपया Haan या Nahi चुनें",
        "en": "Please select Yes or No",
    },
    "लिख लिया। कल की बिक्री भी बताना।": {
        "en": "Saved. Tell me tomorrow's sales too.",
        "hinglish": "Likh liya. Kal ki bikri bhi batana.",
    },
    "कितने की बिक्री हुई?": {
        "en": "How much did you sell in total?",
        "hinglish": "Kitne ki bikri hui?",
    },
    "FSSAI (खाने का लाइसेंस)": {
        "en": "FSSAI (food licence)",
        "hinglish": "FSSAI (khane ka license)",
    },
    "Udyam (छोटे कारोबार का पंजीकरण)": {
        "en": "Udyam (small business registration)",
        "hinglish": "Udyam (chhote karobar ka panjikaran)",
    },
    "*आपका शुरुआती प्लान (अनुमान)*": {
        "en": "*Your initial plan (estimate)*",
        "hinglish": "*Aapka shuruati plan (anuman)*",
    },
    "इनका भाव मेरे पास पक्का नहीं है, दुकान से पूछ लीजिए।": {
        "en": "I am not sure of these prices, so please ask at the shop.",
        "hinglish": "Inka bhaav mere paas pakka nahi hai, dukan se pooch lijiye.",
    },
    "*क्या खरीदना है*": {
        "en": "*What to buy*",
        "hinglish": "*Kya khareedna hai*",
    },
    "*ध्यान रखें*": {
        "en": "*Keep in mind*",
        "hinglish": "*Dhyan rakhein*",
    },
    "*कागज़ जो लग सकते हैं*": {
        "en": "*Documents that may be required*",
        "hinglish": "*Kagaz jo lag sakte hain*",
    },
    "फोटो साफ़ नहीं है। बिल की एक और फोटो भेजिए, या रकम बोलकर बताइए।": {
        "en": "The photo is not clear. Send another photo of the bill, or tell me the amount.",
        "hinglish": "Photo saaf nahi hai. Bill ki ek aur photo bhejiye, ya rakam bolkar bataiye.",
    },
    "लिख लिया।": {
        "en": "Saved.",
        "hinglish": "Likh liya.",
    },
    "1. Haan\n2. Nahi": {
        "hi": "1. हाँ\n2. नहीं",
        "en": "1. Yes\n2. No",
    },
}

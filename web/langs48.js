"use strict";
/* Rishu 48 languages — on-device basic understanding.
   Common phrases (hello / thanks / bye / how are you / help) reply short
   in the selected or detected language. Full free conversation in every
   language needs a real LLM backend (not connected, zero-cost rule) —
   Rishu says so honestly instead of faking it. */
(function () {
  if (!window.RishuLang) return;
  const L = window.RishuLang.LANGUAGES;
  /* code: [name, native, bcp47, dir, hello, thanks, bye, howAreYouReply, fallback] */
  const NEW = {
    or:["Odia","ଓଡ଼ିଆ","or-IN","ltr","ନମସ୍କାର! ମୁଁ ରିଶୁ। କେମିତି ଅଛ?","ଧନ୍ୟବାଦ!","ବିଦାୟ! ପୁଣି ଦେଖାହେବ।","ମୁଁ ଭଲ ଅଛି! ତୁମେ କେମିତି ଅଛ?","ବୁଝିଲି। ଆଉ ଟିକେ କୁହ, ଶୁଣୁଛି।"],
    as:["Assamese","অসমীয়া","as-IN","ltr","নমস্কাৰ! মই ৰিশু। কেনে আছে?","ধন্যবাদ!","বিদায়! আকৌ লগ পাম।","মই ভাল আছোঁ! আপুনি কেনে আছে?","বুজিলোঁ। আৰু অলপ কওক, শুনি আছোঁ।"],
    ne:["Nepali","नेपाली","ne-NP","ltr","नमस्ते! म रिशु हुँ। कस्तो छ?","धन्यवाद!","बिदा! फेरि भेटौंला।","म ठिक छु! तपाईं कस्तो हुनुहुन्छ?","बुझेँ। अलि बढी भन्नुहोस्, सुन्दैछु।"],
    si:["Sinhala","සිංහල","si-LK","ltr","ආයුබෝවන්! මම රිෂු. කොහොමද?","ස්තූතියි!","ආයුබෝවන්! නැවත හමුවෙමු.","මම හොඳින්! ඔයා කොහොමද?","තේරුණා. තව ටිකක් කියන්න, අහගෙන ඉන්නවා."],
    my:["Burmese","မြန်မာ","my-MM","ltr","မင်္ဂလာပါ! ကျွန်တော် Rishu ပါ။ နေကောင်းလား?","ကျေးဇူးတင်ပါတယ်!","သွားတော့မယ်! ပြန်တွေ့ကြမယ်။","နေကောင်းပါတယ်! သင်ရော နေကောင်းလား?","နားလည်ပါတယ်။ နည်းနည်းထပ်ပြောပါ၊ နားထောင်နေပါတယ်။"],
    th:["Thai","ไทย","th-TH","ltr","สวัสดี! ผม Rishu ครับ สบายดีไหม?","ขอบคุณครับ!","ลาก่อน! แล้วเจอกันใหม่","ผมสบายดี! คุณสบายดีไหม?","เข้าใจครับ เล่าเพิ่มอีกหน่อย ผมฟังอยู่"],
    vi:["Vietnamese","Tiếng Việt","vi-VN","ltr","Xin chào! Mình là Rishu. Bạn khỏe không?","Cảm ơn bạn!","Tạm biệt! Hẹn gặp lại.","Mình khỏe! Bạn thế nào?","Mình hiểu. Kể thêm chút nữa nhé, mình đang nghe."],
    id:["Indonesian","Bahasa Indonesia","id-ID","ltr","Halo! Saya Rishu. Apa kabar?","Terima kasih!","Sampai jumpa!","Saya baik! Kamu bagaimana?","Saya paham. Cerita sedikit lagi, saya mendengarkan."],
    ms:["Malay","Bahasa Melayu","ms-MY","ltr","Helo! Saya Rishu. Apa khabar?","Terima kasih!","Selamat tinggal! Jumpa lagi.","Saya sihat! Awak bagaimana?","Saya faham. Cerita sikit lagi, saya mendengar."],
    tl:["Filipino","Filipino","fil-PH","ltr","Kumusta! Ako si Rishu. Kamusta ka?","Salamat!","Paalam! Kita-kits ulit.","Mabuti ako! Ikaw, kamusta?","Naiintindihan ko. Kwento ka pa, nakikinig ako."],
    zh:["Chinese","中文","zh-CN","ltr","你好！我是 Rishu。你好吗？","谢谢你！","再见！下次见。","我很好！你怎么样？","我明白了。再多说一点，我在听。"],
    ja:["Japanese","日本語","ja-JP","ltr","こんにちは！Rishuです。元気ですか？","ありがとう！","さようなら！またね。","元気です！あなたは？","分かりました。もう少し聞かせて、聞いています。"],
    ko:["Korean","한국어","ko-KR","ltr","안녕하세요! 저는 Rishu예요. 잘 지내세요?","감사합니다!","안녕히 가세요! 또 만나요.","저는 잘 지내요! 당신은요?","알겠어요. 조금 더 말해 주세요, 듣고 있어요."],
    ru:["Russian","Русский","ru-RU","ltr","Привет! Я Rishu. Как дела?","Спасибо!","Пока! До встречи.","У меня всё хорошо! А у тебя?","Понял. Расскажи ещё немного, я слушаю."],
    uk:["Ukrainian","Українська","uk-UA","ltr","Привіт! Я Rishu. Як справи?","Дякую!","Бувай! До зустрічі.","У мене все добре! А в тебе?","Зрозумів. Розкажи ще трохи, я слухаю."],
    de:["German","Deutsch","de-DE","ltr","Hallo! Ich bin Rishu. Wie geht es dir?","Danke schön!","Tschüss! Bis bald.","Mir geht es gut! Und dir?","Verstanden. Erzähl noch ein bisschen, ich höre zu."],
    it:["Italian","Italiano","it-IT","ltr","Ciao! Sono Rishu. Come stai?","Grazie!","Arrivederci! A presto.","Sto bene! E tu?","Capito. Raccontami ancora un po', ti ascolto."],
    pt:["Portuguese","Português","pt-PT","ltr","Olá! Sou o Rishu. Como estás?","Obrigado!","Adeus! Até logo.","Estou bem! E tu?","Entendi. Conta mais um pouco, estou a ouvir."],
    nl:["Dutch","Nederlands","nl-NL","ltr","Hallo! Ik ben Rishu. Hoe gaat het?","Dank je wel!","Tot ziens!","Met mij gaat het goed! En met jou?","Begrepen. Vertel nog wat meer, ik luister."],
    pl:["Polish","Polski","pl-PL","ltr","Cześć! Jestem Rishu. Jak się masz?","Dziękuję!","Do zobaczenia!","U mnie dobrze! A u ciebie?","Rozumiem. Opowiedz jeszcze trochę, słucham."],
    tr:["Turkish","Türkçe","tr-TR","ltr","Merhaba! Ben Rishu. Nasılsın?","Teşekkürler!","Hoşça kal! Görüşürüz.","İyiyim! Sen nasılsın?","Anladım. Biraz daha anlat, dinliyorum."],
    fa:["Persian","فارسی","fa-IR","rtl","سلام! من ریشو هستم. چطوری؟","ممنون!","خداحافظ! دوباره می‌بینمت.","من خوبم! تو چطوری؟","فهمیدم. کمی بیشتر بگو، گوش می‌دهم."],
    he:["Hebrew","עברית","he-IL","rtl","שלום! אני Rishu. מה שלומך?","תודה!","להתראות! נתראה שוב.","אני בסדר! ומה איתך?","הבנתי. ספר עוד קצת, אני מקשיב."],
    sw:["Swahili","Kiswahili","sw-KE","ltr","Jambo! Mimi ni Rishu. Habari yako?","Asante sana!","Kwaheri! Tutaonana tena.","Mimi ni mzima! Wewe je?","Nimeelewa. Niambie zaidi kidogo, ninasikiliza."],
    ha:["Hausa","Hausa","ha-NG","ltr","Sannu! Ni ne Rishu. Lafiya lau?","Na gode!","Sai an jima!","Lafiya lau! Kai fa?","Na gane. Kara gaya mini kadan, ina sauraro."],
    yo:["Yoruba","Yorùbá","yo-NG","ltr","Bawo ni! Emi ni Rishu. Se alafia ni?","E seun!","O dabọ! A o tun rira.","Mo wa daadaa! Iwo nko?","Mo ye mi. So die sii, mo n gbo."],
    am:["Amharic","አማርኛ","am-ET","ltr","ሰላም! እኔ Rishu ነኝ። እንዴት ነሽ?","አመሰግናለሁ!","ቻው! እንደገና እንገናኝ።","እኔ ደህና ነኝ! አንተስ?","ገብቶኛል። ትንሽ ተጨማሪ ንገረኝ፣ እያዳመጥኩ ነው።"],
    el:["Greek","Ελληνικά","el-GR","ltr","Γεια σου! Είμαι ο Rishu. Τι κάνεις?","Ευχαριστώ!","Αντίο! Τα λέμε ξανά.","Είμαι καλά! Εσύ?","Κατάλαβα. Πες μου λίγο ακόμα, ακούω."],
    cs:["Czech","Čeština","cs-CZ","ltr","Ahoj! Jsem Rishu. Jak se máš?","Děkuji!","Nashledanou! Uvidíme se znovu.","Mám se dobře! A ty?","Rozumím. Řekni ještě trochu, poslouchám."],
    sv:["Swedish","Svenska","sv-SE","ltr","Hej! Jag är Rishu. Hur mår du?","Tack så mycket!","Hej då! Vi ses igen.","Jag mår bra! Och du?","Jag förstår. Berätta lite mer, jag lyssnar."],
    da:["Danish","Dansk","da-DK","ltr","Hej! Jeg er Rishu. Hvordan har du det?","Mange tak!","Farvel! Vi ses igen.","Jeg har det godt! Og dig?","Forstået. Fortæl lidt mere, jeg lytter."],
    fi:["Finnish","Suomi","fi-FI","ltr","Hei! Olen Rishu. Mitä kuuluu?","Kiitos paljon!","Näkemiin! Nähdään taas.","Minulle kuuluu hyvää! Entä sinulle?","Ymmärrän. Kerro vielä vähän, kuuntelen."]
  };
  for (const [code, v] of Object.entries(NEW)) {
    if (L[code]) continue;
    L[code] = {
      name: v[0], native: v[1], bcp47: v[2], dir: v[3],
      greeting: v[4], hero: v[4], placeholder: "Message Rishu…",
      hello: v[4], thanks: v[5], bye: v[6], how: v[7], fallback: v[8],
      remember: "OK: ", memoryOff: v[8], remind: "OK — ", remindTail: "",
      plan: v[8], planSteps: ["", ""], goal: v[8], approval: v[8],
      approved: "OK.", cancelled: "OK.", listening: "…", voiceOff: v[8], voiceNA: v[8],
      presence: { idle: v[1], thinking: "…", listening: "…", speaking: "…" },
      nav: { chat: "Chat", feed: "Feed", ideas: "Ideas", goals: "Goals", library: "Library", settings: "Settings", connect: "Connect", plans: "Plans", memory: "Memory" },
      quick: ["Plan my day", "Remind me at 7:30 pm"]
    };
  }
  window.RishuLang.codes = Object.keys(L);

  /* ---- detection: scripts first, then greeting keywords ---- */
  const SCRIPTS48 = [
    ["or", /[\u0B00-\u0B7F]/g], ["si", /[\u0D80-\u0DFF]/g],
    ["my", /[\u1000-\u109F]/g], ["th", /[\u0E00-\u0E7F]/g],
    ["ja", /[\u3040-\u30FF]/g], ["ko", /[\uAC00-\uD7AF]/g],
    ["zh", /[\u4E00-\u9FFF]/g], ["el", /[\u0370-\u03FF]/g],
    ["he", /[\u0590-\u05FF]/g], ["am", /[\u1200-\u137F]/g],
    ["cyr", /[\u0400-\u04FF]/g]
  ];
  const GREET = {
    vi:["xin chào","cảm ơn","tạm biệt"], id:["halo","apa kabar","terima kasih","selamat"],
    ms:["apa khabar","terima kasih"], tl:["kumusta","salamat","paalam"],
    de:["hallo","danke","tschüss","wie geht"], it:["ciao","grazie","come stai"],
    pt:["olá","obrigado","obrigada","como estás"], nl:["hallo","dank je","hoe gaat"],
    pl:["cześć","dziękuję","jak się masz"], tr:["merhaba","teşekkür","nasılsın"],
    sw:["jambo","asante","habari"], ha:["sannu","na gode","lafiya"],
    yo:["bawo ni","e seun"], cs:["ahoj","děkuji","jak se máš"],
    sv:["hej","tack så","hur mår"], da:["hej","mange tak","hvordan har"],
    fi:["hei","kiitos","mitä kuuluu"], ne:["नमस्ते","धन्यवाद"]
  };
  const origDetect = window.RishuLang.detect;
  window.RishuLang.detect = function (text) {
    text = String(text || "").trim();
    if (!text) return origDetect(text);
    const letters = (text.match(/\p{L}/gu) || []).length || 1;
    for (const [code, re] of SCRIPTS48) {
      const n = (text.match(re) || []).length;
      if (n / letters >= 0.3) {
        let c = code;
        if (code === "cyr") c = /[іїєґІЇЄҐ]/.test(text) ? "uk" : "ru";
        return { code: c, confidence: 0.9, script: code };
      }
    }
    if (/[پچگژ]/.test(text)) return { code: "fa", confidence: 0.85, script: "arab" };
    const low = " " + text.toLowerCase() + " ";
    for (const [code, words] of Object.entries(GREET))
      if (words.some((w) => low.includes(w))) return { code, confidence: 0.8, script: "latin" };
    return origDetect(text);
  };

  /* ---- common-phrase short reply in the given language ---- */
  const PHRASE = [
    ["how", /how are you|eppadi iruka|epdi iruka|kaise ho|kya haal|como estás|como estas|comment vas|wie geht|come stai|nasılsın|apa kabar|kumusta|habari|mitä kuuluu|hur mår|jak się masz|jak se máš|كيف حالك|元気ですか|你好吗|잘 지내|как дела|як справи|τι κάνεις|מה שלומך|چطوری|कस्तो छ|କେମିତି ଅଛ|কেনে আছে|කොහොමද|နေကောင်းလား|สบายดีไหม|bạn khỏe không/i],
    ["thanks", /thank|nandri|நன்றி|धन्यवाद|shukriya|gracias|merci|danke|grazie|obrigad|dank je|dziękuję|teşekkür|asante|na gode|kiitos|tack|děkuji|ευχαριστώ|תודה|ممنون|شكرا|谢谢|ありがとう|감사|спасибо|дякую|terima kasih|salamat|cảm ơn|ขอบคุณ|ကျေးဇူး|ස්තූතියි|ধন্যবাদ|ଧନ୍ୟବାଦ|አመሰግናለሁ/i],
    ["bye", /\bbye\b|good ?night|see you|poitu varen|adios|adiós|au revoir|tschüss|arrivederci|adeus|tot ziens|do zobaczenia|hoşça kal|kwaheri|näkemiin|hej då|nashledanou|αντίο|להתראות|خداحافظ|مع السلامة|再见|さようなら|안녕히|пока|бувай|selamat tinggal|paalam|tạm biệt|ลาก่อน|ආයුබෝවන්.*නැවත|ବିଦାୟ|বিদায়|ቻው/i],
    ["hello", /^(hi|hello|hey|vanakkam|namaste|hola|bonjour|hallo|ciao|olá|ola|cześć|merhaba|jambo|sannu|bawo|ahoj|hej|hei|xin chào|kumusta|apa khabar|selamat|مرحبا|سلام|שלום|γεια|你好|こんにちは|안녕|привет|привіт|ନମସ୍କାର|নমস্কাৰ|नमस्ते|ආයුබෝවන්|မင်္ဂလာပါ|สวัสดี|ሰላም)[\s!.،。]*$/i]
  ];
  window.RishuLang.phraseReply = function (text, code) {
    const s = L[code]; if (!s) return null;
    const t = String(text || "").trim();
    for (const [kind, re] of PHRASE) {
      if (re.test(t)) {
        if (kind === "hello") return s.hello;
        if (kind === "thanks") return s.thanks;
        if (kind === "bye") return s.bye || s.thanks;
        if (kind === "how") return s.how || s.hello;
      }
    }
    return null;
  };
  window.RishuLang.count = Object.keys(L).length;
})();

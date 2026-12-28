// "Who is Abdelkrim Ouanzar": text supplied by the library (Arabic original; French and English are translations).
(() => {
  const about = window.slr1About = {
 "ar": {
  "title": "من هو عبد الكريم وانزار؟",
  "short": "المرحوم الأستاذ عبد الكريم وانزار، مربٍّ من ولاية سعيدة، تحمل المكتبة اسمه.",
  "listen": "استمع",
  "text": [
   "بسم الله الرحمن الرحيم،",
   "يسعدنا في مستهل هذا اللقاء الثقافي أن نستذكر قامةً تربويةً وتعليميةً شامخة، ارتبط اسمها بتاريخ التعليم وتكوين الأجيال في ولاية سعيدة؛ إنه المرحوم الأستاذ عبد الكريم وانزار.",
   "بعد أن تلقى تكوينه العالي في مجال الهندسة المعمارية بباريس، آثر الفقيد العودة إلى أرض الوطن وإلى مسقط رأسه مدينة سعيدة مع فجر الاستقلال، ليختار رسالة التعليم النبيلة. استهل مسيرته المهنية أستاذاً بإكمالية \"مولود فرعون\"، قبل أن يتولى إدارة المعهد التكنولوجي للتربية \"أحمد مدغري\" بسعيدة، حيث أشرف على تكوين مئات المعلمين والأساتذة الذين حملوا مشعل العلم في ربوع الوطن.",
   "عُرف الأستاذ عبد الكريم وانزار بتفانيه الكبير، وصرامته التربوية، وحرصه الدائم على غرس قيم الانضباط والعمل الجاد وحب المعرفة. وعرفاناً بعطائه المتواصل وخدمته الجليلة لقطاع التربية والثقافة، خُلّد اسمه بإطلاقه على المكتبة الرئيسية للمطالعة العمومية لولاية سعيدة، لتظل سيرته منارةً للأجيال الصاعدة.",
   "رحم الله الفقيد، وجعل ما قدّمه في ميزان حسناته."
  ]
 },
 "fr": {
  "title": "Qui est Abdelkrim Ouanzar ?",
  "short": "Le regretté professeur Abdelkrim Ouanzar, éducateur de la wilaya de Saïda, a donné son nom à la bibliothèque.",
  "listen": "Écouter",
  "text": [
   "Au nom de Dieu, le Tout Miséricordieux, le Très Miséricordieux.",
   "Nous avons le plaisir, en ouverture de cette rencontre culturelle, d’évoquer une grande figure de l’éducation et de l’enseignement, dont le nom est lié à l’histoire de l’enseignement et de la formation des générations dans la wilaya de Saïda : le regretté professeur Abdelkrim Ouanzar.",
   "Après une formation supérieure en architecture à Paris, il choisit de rentrer au pays, dans sa ville natale de Saïda, à l’aube de l’indépendance, pour se consacrer à la noble mission de l’enseignement. Il débuta comme professeur au collège « Mouloud Feraoun », avant de diriger l’Institut de technologie de l’éducation « Ahmed Medeghri » de Saïda, où il supervisa la formation de centaines d’instituteurs et de professeurs qui ont porté le flambeau du savoir à travers le pays.",
   "Le professeur Abdelkrim Ouanzar était connu pour son grand dévouement, sa rigueur pédagogique et son souci constant d’inculquer la discipline, le travail sérieux et l’amour du savoir. En reconnaissance de son engagement et des services rendus à l’éducation et à la culture, son nom a été donné à la bibliothèque principale de lecture publique de la wilaya de Saïda, afin que son parcours reste un phare pour les nouvelles générations.",
   "Que Dieu lui accorde Sa miséricorde et inscrive son œuvre au compte de ses bonnes actions."
  ]
 },
 "en": {
  "title": "Who was Abdelkrim Ouanzar?",
  "short": "The late Professor Abdelkrim Ouanzar was an educator from Saïda. The library bears his name.",
  "listen": "Listen",
  "text": [
   "In the name of God, the Most Gracious, the Most Merciful.",
   "At the opening of this cultural gathering, we are pleased to remember a great figure of education and teaching, whose name is tied to the history of schooling and the training of generations in the wilaya of Saïda: the late Professor Abdelkrim Ouanzar.",
   "After higher studies in architecture in Paris, he chose to return to his homeland and his home town of Saïda at the dawn of independence, and took up the noble mission of teaching. He began as a teacher at the “Mouloud Feraoun” middle school, then headed the “Ahmed Medeghri” Institute of Educational Technology in Saïda, where he oversaw the training of hundreds of teachers who carried the torch of knowledge across the country.",
   "Professor Abdelkrim Ouanzar was known for his great dedication, his rigour as an educator and his constant wish to instil discipline, hard work and love of knowledge. In recognition of his service to education and culture, the main public reading library of the wilaya of Saïda was named after him, so that his life remains a beacon for coming generations.",
   "May God have mercy on him and count his work among his good deeds."
  ]
 }
};
  const card = document.createElement('details');
  card.id = 'aboutCard';
  function paint() {
    const lang = window.slr1Lang.get(), a = about[lang];
    card.lang = lang; card.dir = lang === 'ar' ? 'rtl' : 'ltr';
    const title = document.createElement('summary'); title.textContent = '👤 ' + a.title;
    const photo = document.createElement('img'); photo.src = 'ouanzar.webp'; photo.alt = a.title;
    card.replaceChildren(title, photo, ...a.text.map(line => Object.assign(document.createElement('p'), { textContent: line })));
  }
  paint();
  addEventListener('slr1lang', paint);
  document.querySelector('header')?.after(card);
})();

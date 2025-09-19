// LocalStorage keys
const LS = {
  completed: "aceable_demo_completed"
};

function getCompleted(){
  try{
    return JSON.parse(localStorage.getItem(LS.completed) || "[]");
  }catch{ return []; }
}
function setCompleted(arr){
  localStorage.setItem(LS.completed, JSON.stringify(arr));
}

function totalLessons(){
  return COURSE_LEVELS.reduce((sum, lvl)=> sum + lvl.lessons.length, 0);
}

function isLessonDone(levelId, lessonId){
  return getCompleted().some(x => x.levelId===levelId && x.lessonId===lessonId);
}
function markLessonDone(levelId, lessonId){
  const cur = getCompleted();
  if (!isLessonDone(levelId, lessonId)){
    cur.push({levelId, lessonId, ts: Date.now()});
    setCompleted(cur);
  }
}

function levelStatus(level){
  const doneCount = level.lessons.filter(ls => isLessonDone(level.id, ls.id)).length;
  if (doneCount === level.lessons.length) return "done";
  // locked unless all previous levels are complete
  const idx = COURSE_LEVELS.findIndex(l => l.id === level.id);
  if (idx > 0){
    const prev = COURSE_LEVELS[idx-1];
    const prevDone = prev.lessons.every(ls => isLessonDone(prev.id, ls.id));
    if (!prevDone) return "locked";
  }
  return "active";
}

function courseProgressPct(){
  const done = getCompleted().length;
  return Math.round((done / totalLessons()) * 100);
}

function updateDashboardProgress(){
  const pct = courseProgressPct();
  document.getElementById("progressBar").style.width = pct+"%";
  document.getElementById("progressPct").textContent = pct+"%";
}

function renderCourse(openLevelId=1){
  // Left sidebar: levels
  const ul = document.getElementById("levelsList");
  ul.innerHTML = "";
  COURSE_LEVELS.forEach(level => {
    const li = document.createElement("li");
    const st = levelStatus(level);
    li.className = st;
    li.innerHTML = `
      <span class="dot"></span>
      <div class="title">${level.title}</div>
      <div class="status">${st==="done"?"Completed":st==="active"?"In progress":"Locked"}</div>
      <a class="ghost ${st==="locked"?"disabled":""}" href="/level/${level.id}">Open</a>
    `;
    ul.appendChild(li);
  });

  // small progress
  const pct = courseProgressPct();
  document.getElementById("miniBar").style.width = pct+"%";

  // content: lessons of selected
  const level = COURSE_LEVELS.find(l => l.id===openLevelId) || COURSE_LEVELS[0];
  document.getElementById("levelTitle").textContent = level.title;
  const lessons = document.createElement("div");
  lessons.className = "lesson-list";
  const locked = levelStatus(level)==="locked";
  if (locked){
    lessons.innerHTML = `<div class="lesson-item">🔒 This level is locked. Complete previous levels to unlock.</div>`;
  }else{
    level.lessons.forEach(ls => {
      const done = isLessonDone(level.id, ls.id);
      const href = `/level/${level.id}/lesson/${ls.id}`;
      const badge = done ? "Completed" : "Not started";
      lessons.innerHTML += `
        <div class="lesson-item">
          <div>
            <div><strong>${ls.title}</strong></div>
            <div class="badge">${badge}</div>
          </div>
          <a class="ghost play" href="${href}">Open</a>
        </div>
      `;
    });
  }
  const cont = document.getElementById("lessonsContainer");
  cont.innerHTML = "";
  cont.appendChild(lessons);

  // continue button -> first incomplete lesson
  const next = nextIncomplete();
  const btn = document.getElementById("continueBtn");
  if (next){
    btn.href = `/level/${next.levelId}/lesson/${next.lessonId}`;
    btn.textContent = "Continue Your Course";
    btn.disabled = false;
  }else{
    btn.textContent = "Course Completed 🎉";
    btn.removeAttribute("href");
    btn.disabled = true;
  }
}

function nextIncomplete(){
  for (const level of COURSE_LEVELS){
    if (levelStatus(level)==="locked") return null;
    for (const ls of level.lessons){
      if (!isLessonDone(level.id, ls.id)){
        return {levelId: level.id, lessonId: ls.id};
      }
    }
  }
  return null;
}

function setupComplete(levelId, lessonId){
  const btn = document.getElementById("completeBtn");
  btn.addEventListener("click", () => {
    markLessonDone(levelId, lessonId);
    alert("Marked as complete!");
    window.location.href = "/course";
  });
}

// Text-to-speech
let utterance;
function setupTTS(){
  const btn = document.getElementById("ttsToggle");
  const text = document.getElementById("lessonText").innerText;
  btn.addEventListener("click", () => {
    if (speechSynthesis.speaking){
      speechSynthesis.cancel();
      btn.textContent = "🔊 Audio Read‑Along";
      return;
    }
    utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0; // normal speed
    speechSynthesis.speak(utterance);
    btn.textContent = "⏸️ Stop Read‑Along";
  });
}

function prevPage(){}
function nextPage(){}

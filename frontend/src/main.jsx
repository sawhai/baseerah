import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
const colors = ["#0f766e", "#b45309", "#2563eb", "#7c3aed", "#db2777", "#475569"];

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, {headers: {"Content-Type": "application/json", ...(options.headers || {})}, ...options});
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || "حدث خطأ غير متوقع");
  return body;
}

function App() {
  const [room, setRoom] = useState(null);
  const [screen, setScreen] = useState("home");
  const [error, setError] = useState("");
  const [admin, setAdmin] = useState(false);
  const [busy, setBusy] = useState(false);

  const createRoom = async (mode) => {
    setBusy(true); setError("");
    try { const data = await request("/api/sessions", {method: "POST", body: JSON.stringify({mode, questions_per_category: 6, timer_seconds: 30})}); setRoom(data.session); setScreen("lobby"); }
    catch (e) { setError(e.message); } finally { setBusy(false); }
  };

  if (admin) return <AdminPanel onBack={() => setAdmin(false)} />;
  if (screen === "home") return <Home onCreate={createRoom} onAdmin={() => setAdmin(true)} busy={busy} error={error} />;
  return <Game room={room} setRoom={setRoom} screen={screen} setScreen={setScreen} error={error} setError={setError} />;
}

function Home({onCreate, onAdmin, busy, error}) {
  return <main className="shell home"><div className="brand-mark">ب</div><p className="eyebrow">لعبة المعرفة الجماعية</p><h1>بصيرة</h1><p className="subtitle">أسئلة تجمعنا، ومعرفة تنيرنا</p><div className="hero-card"><span className="spark">✦</span><p>أنشئ غرفة وابدأ تحدياً تعليمياً مع العائلة والأصدقاء.</p><div className="actions"><button className="primary" disabled={busy} onClick={() => onCreate("turn_based")}>إنشاء غرفة</button><button className="secondary" disabled={busy} onClick={() => onCreate("buzzer")}>وضع الجرس</button></div><small>الوضع الافتراضي: تناوب الفرق على اختيار الأسئلة</small></div>{error && <p className="error">{error}</p>}<button className="text-button" onClick={onAdmin}>لوحة إدارة المحتوى</button></main>;
}

function Game({room: initialRoom, setRoom, screen, setScreen, error, setError}) {
  const [room, setLocalRoom] = useState(initialRoom);
  const [teamName, setTeamName] = useState("");
  const [teamId, setTeamId] = useState(() => Number(localStorage.getItem(`baseerah-team-${initialRoom?.room_code}`)) || null);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState(null);
  const [timer, setTimer] = useState(30);
  const [timerQuestionId, setTimerQuestionId] = useState(null);
  const [fiftyOptions, setFiftyOptions] = useState(null);
  const [answeredItem, setAnsweredItem] = useState(null);
  const timeoutHandledFor = useRef(null);
  const currentQuestion = room?.board?.find((item) => item.id === room.active_question_id);
  // This screen is the shared host board. It always manages the team whose turn is displayed.
  const actingTeamId = room?.active_team_id || teamId;

  const sync = (data) => { setLocalRoom(data); setRoom(data); };
  useEffect(() => {
    if (!room?.room_code) return;
    let socket;
    try { socket = new WebSocket(`${API.replace(/^http/, "ws")}/ws/game/${room.room_code}`); socket.onmessage = (event) => { const message = JSON.parse(event.data); if (message.type === "state") sync(message.data); }; } catch (_) {}
    return () => socket?.close();
  }, [room?.room_code]);
  useEffect(() => {
    if (!currentQuestion) { setTimerQuestionId(null); return; }
    const startedAt = room.question_started_at ? new Date(room.question_started_at).getTime() : Date.now();
    const remainingSeconds = () => Math.max(0, Math.ceil((startedAt + (room.timer_seconds || 30) * 1000 - Date.now()) / 1000));
    setTimer(remainingSeconds());
    setTimerQuestionId(currentQuestion.id);
    const id = setInterval(() => setTimer(remainingSeconds()), 250);
    return () => clearInterval(id);
  }, [currentQuestion?.id, room?.question_started_at, room?.timer_seconds]);

  const call = async (path, options = {}) => { try { const data = await request(path, options); sync(data.session || data); return data; } catch (e) { setError(e.message); return null; } };
  const join = async () => { if (!teamName.trim()) return; const data = await call(`/api/sessions/${room.room_code}/teams`, {method: "POST", body: JSON.stringify({name: teamName, color: colors[room.teams.length % colors.length]})}); if (data) { setTeamId(data.team.id); localStorage.setItem(`baseerah-team-${room.room_code}`, data.team.id); setTeamName(""); } };
  const start = () => call(`/api/sessions/${room.room_code}/start`, {method: "POST"});
  const select = (item) => { if (!actingTeamId || room.status !== "in_progress") return; call(`/api/sessions/${room.room_code}/select/${item.id}?team_id=${actingTeamId}`, {method: "POST"}); setResult(null); setAnsweredItem(null); setAnswer(""); setFiftyOptions(null); timeoutHandledFor.current = null; };
  const submit = async (value = answer) => { if (!currentQuestion || !actingTeamId || (!value && timer > 0)) return; const item = currentQuestion; const data = await call(`/api/sessions/${room.room_code}/answer/${currentQuestion.id}`, {method: "POST", body: JSON.stringify({team_id: actingTeamId, answer: value})}); if (data) { setAnsweredItem(item); setResult(data.result); } };
  const nextQuestion = () => { setResult(null); setAnsweredItem(null); setAnswer(""); setFiftyOptions(null); };
  useEffect(() => {
    if (!currentQuestion || timerQuestionId !== currentQuestion.id || timer > 0 || timeoutHandledFor.current === currentQuestion.id) return;
    timeoutHandledFor.current = currentQuestion.id;
    submit("");
  }, [timer, timerQuestionId, currentQuestion?.id]);
  const powerup = async (name) => { if (!actingTeamId) return; const data = await call(`/api/sessions/${room.room_code}/powerup`, {method: "POST", body: JSON.stringify({team_id: actingTeamId, powerup: name})}); if (data?.options) setFiftyOptions(data.options); };
  const placeTrap = (item) => call(`/api/sessions/${room.room_code}/trap`, {method: "POST", body: JSON.stringify({team_id: actingTeamId, game_question_id: item.id})});
  const categories = useMemo(() => [...new Map(room.board.map((item) => [item.category_id, item])).values()], [room.board]);

  return <main className="shell game"><header className="topbar"><button className="text-button" onClick={() => location.reload()}>خروج</button><div className="room-code">الغرفة <strong>{room.room_code}</strong></div><div className="mini-brand">بصيرة</div></header>{room.content_status === "source_checked_review" && <p className="notice">وضع تجريبي: الأسئلة الحالية موثقة بالمصادر وتنتظر مراجعة دينية نهائية.</p>}{error && <p className="error">{error}</p>}{screen === "lobby" && room.status === "lobby" ? <section className="lobby"><p className="eyebrow">بانتظار الفرق</p><h2>أهلاً بكم في الغرفة</h2><div className="team-join"><input value={teamName} onChange={(e) => setTeamName(e.target.value)} onKeyDown={(e) => e.key === "Enter" && join()} placeholder="اسم الفريق"/><button className="primary" onClick={join}>انضمام</button></div><div className="team-list">{room.teams.map((team) => <div className="team-chip" key={team.id} style={{borderColor: team.color}}><span style={{background: team.color}}></span>{team.name}</div>)}</div><button className="primary wide" disabled={room.teams.length < 2} onClick={start}>ابدأ اللعبة <span>←</span></button><p className="muted">تحتاج اللعبة إلى فريقين على الأقل</p></section> : <section className="play"><Scoreboard teams={room.teams} activeTeamId={room.active_team_id} /><div className="board-wrap"><div className="board-head"><div><p className="eyebrow">لوحة التحدي</p><h2>{room.status === "finished" ? "انتهت اللعبة" : "اختر سؤالاً"}</h2></div><div className="turn-note">{room.status === "finished" ? "أحسنتم جميعاً" : `دور ${room.teams.find((team) => team.id === room.active_team_id)?.name || "الفريق"}`}</div></div><div className="board" style={{gridTemplateColumns: `repeat(${categories.length || 6}, minmax(100px, 1fr))`}}>{categories.map((category) => <div className="category-title" key={category.category_id}>{category.category}</div>)}{[100,200,300,400,500,600].map((points) => categories.map((category) => { const item = room.board.find((cell) => cell.category_id === category.category_id && cell.points === points); return <button key={`${category.category_id}-${points}`} className={`cell ${item?.is_answered ? "answered" : ""} ${item?.trap ? "trapped" : ""}`} disabled={!item || item.is_answered || room.status !== "in_progress"} onClick={() => item && select(item)}>{item?.is_answered ? "✓" : item?.trap ? "⚑" : item ? points : "—"}</button>; }))}</div></div>{(currentQuestion || (result && answeredItem)) && <QuestionPanel item={currentQuestion || answeredItem} timer={timer} answer={answer} setAnswer={setAnswer} onSubmit={submit} onPowerup={powerup} onTrap={() => placeTrap(currentQuestion || answeredItem)} onNext={nextQuestion} result={result} fiftyOptions={fiftyOptions} team={room.teams.find((team) => team.id === actingTeamId)} />}{!currentQuestion && !result && room.status === "in_progress" && <p className="muted center">اختر خانة من اللوحة لعرض السؤال</p>}{room.status === "finished" && <FinalLeaderboard teams={room.teams} />}</section>}</main>;
}

function Scoreboard({teams, activeTeamId}) { return <div className="scoreboard">{teams.map((team) => <div className={`score-card ${team.id === activeTeamId ? "active" : ""}`} key={team.id} style={{"--team": team.color}}><span>{team.name}</span><strong>{team.score}</strong></div>)}</div>; }

function QuestionPanel({item, timer, answer, setAnswer, onSubmit, onPowerup, onTrap, onNext, result, fiftyOptions, team}) {
  const options = fiftyOptions || item.question?.options || [];
  return <div className="question-modal"><div className="question-top"><span>{item.category} · {item.points} نقطة</span><strong className={timer < 10 ? "urgent" : ""}>{timer} ثانية</strong></div><h3>{item.question?.text_ar}</h3>{result ? <div className={`result ${result.correct ? "correct" : "wrong"}`}><strong>{result.timed_out ? "انتهى الوقت ⏱" : result.correct ? "إجابة صحيحة ✓" : "إجابة غير صحيحة"}</strong><p>{result.points_delta > 0 ? `+${result.points_delta}` : result.points_delta} نقطة</p><p>{result.explanation_ar}</p><small>المصدر: {result.source}</small><button className="primary next-question" onClick={onNext}>السؤال التالي</button></div> : <><div className="answers">{options.map((option) => <button key={option} className="answer-button" onClick={() => {setAnswer(option); onSubmit(option)}}>{option}</button>)}</div><div className="answer-row"><input value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="أو اكتب الإجابة هنا"/><button className="primary" onClick={() => onSubmit()}>إرسال</button></div><div className="powerups"><button disabled={!team?.powerups_remaining?.fifty_fifty} onClick={() => onPowerup("fifty_fifty")}>احذف إجابتين</button><button disabled={!team?.powerups_remaining?.double_points} onClick={() => onPowerup("double_points")}>مضاعفة النقاط</button><button disabled={!team?.powerups_remaining?.trap} onClick={onTrap}>فخ على خانة</button></div></>}</div>;
}

function FinalLeaderboard({teams}) {
  const highestScore = teams[0]?.score ?? 0;
  const winners = teams.filter((team) => team.score === highestScore);
  const winnerText = winners.length === 1 ? `مبروك لفريق ${winners[0].name}!` : `تعادل ${winners.map((team) => team.name).join(" و ")}!`;
  return <section className="final-leaderboard"><span className="trophy">🏆</span><p className="eyebrow">انتهت المنافسة</p><h2>{winnerText}</h2><p className="muted">النتيجة النهائية</p><ol>{teams.map((team, index) => <li key={team.id} className={team.score === highestScore ? "champion" : ""}><span className="rank">{index + 1}</span><span className="team-name"><i style={{background: team.color}}></i>{team.name}</span><strong>{team.score} نقطة</strong></li>)}</ol></section>;
}

function AdminPanel({onBack}) { const [questions, setQuestions] = useState([]); const [token, setToken] = useState(""); const [file, setFile] = useState(null); const [message, setMessage] = useState(""); const load = async () => { try { setQuestions(await request("/api/questions")); } catch (e) { setMessage(e.message); } }; useEffect(() => { load(); }, []); const upload = async () => { if (!file) return; const form = new FormData(); form.append("file", file); const response = await fetch(`${API}/api/questions/import`, {method: "POST", headers: {"X-Admin-Token": token}, body: form}); const data = await response.json(); setMessage(response.ok ? `تم استيراد ${data.imported} سؤال` : data.detail); load(); }; return <main className="shell admin"><button className="text-button" onClick={onBack}>← العودة</button><p className="eyebrow">إدارة المحتوى</p><h1>مراجعة بنك الأسئلة</h1><p className="muted">تظهر هنا الأسئلة الوهمية وغير الموثقة كي يستطيع المراجع استبدالها قبل تفعيلها.</p><div className="admin-tools"><input type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder="رمز الإدارة"/><input type="file" accept=".json,.csv" onChange={(e) => setFile(e.target.files[0])}/><button className="primary" onClick={upload}>استيراد</button></div>{message && <p className="notice">{message}</p>}<div className="question-table"><div className="table-row table-head"><span>السؤال</span><span>الفئة</span><span>الحالة</span></div>{questions.slice(0, 25).map((question) => <div className="table-row" key={question.id}><span>{question.text_ar}</span><span>{question.category_id}</span><span className={question.verified ? "verified" : "unverified"}>{question.verified ? "موثق" : "يحتاج مراجعة"}</span></div>)}</div></main>; }

createRoot(document.getElementById("root")).render(<App />);

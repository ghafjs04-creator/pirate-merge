// 밸런스 측정용 봇. 게임 파일은 건드리지 않는다.
//
// 사용법: 브라우저에서 index.html을 연 탭의 콘솔(또는 Claude 브라우저 패널의 javascript 실행)에
// 이 파일 내용을 붙여 넣고 실행한 뒤:
//   await measure(20, false)                      // 노제약 20판 (시드 S0~S19)
//   await measure(20, true)                       // 풀제약(난이도 7단계) 20판
//   await measure(20, true, 'CONFIG.enemy.fieldCap = 45;')   // 후보 수치를 시뮬레이션 안에서만 적용
//   await measure(20, true, "HOLD = () => setMode('front', 2); HOLD();")   // 공격하지 않을 때 늘 전선(3단계)
//   await measure(20, false, 'IDLE = SMART;')   // 전선 봇: 여유 있을 때만 전선, 다치면 기지 (농성 봇과 비교)
// 각 판은 숨긴 iframe에서 새 게임으로 돌린다. 페이지 HTML은 data: URL이면 주소에서, 아니면 fetch로 가져온다.
//
// 봇의 판단 (docs/balance-log.md "측정 방법"과 같음):
// - 자동 합성(평소 출전 기준 아래만, 인구가 차면 1급 이하 전부), 미네랄 생기면 즉시 시민 뽑기, 싼 업그레이드 구매
// - 예상 전투력(공격 합 × 체력 합)이 목표의 K배면 전군 공격, 체력 35% 미만이면 후퇴, 공격 중 55% 미만이면 포션
// - 5번 건물은 최종 보스를 이길 힘이 될 때 부숨
// - 지점의 적을 다 잡았고 미네랄이 거의 없으면 모자라도 보스에 도전 (원작 방식 경제)
// - 안 하는 것: 해고, 이벤트, 부대 분할, 전진 사냥, 고급 뽑기, 전설 상점, 보스 특성 대비

window.BOT = `
renderList = () => {}; renderRun = () => {}; toast = () => {};
chooseLegend = u => setLegendGroup(u, 'sniper');   // 전설 기능: 봇은 늘 저격(보스 딜)
var CARD_PRI = ['전군 정비', '군자금', '저격 훈련', '광역 훈련', '전사 훈련'];
var eff = u => ({ d: u.atk * u.aps * upMul(u, 'atk') * (u.grade === LEGEND ? 1 + legendVal('atk') : 1), h: u.hp * upMul(u, 'def'), hm: u.maxHp * upMul(u, 'def') });
var power = useMax => { let d = 0, h = 0; for (const u of units) { const e = eff(u); d += e.d; h += useMax ? e.hm : e.h; } return d * h; };
var K = 2.5;
var UPG_W = {};   // 업그레이드 고를 때 기능별 비용 가중치 (작을수록 먼저 삼, Infinity면 안 삼). 예: {splash: 0.25} 광역 우선, {splash: Infinity} 광역 안 삼
var bossTerm = e => e ? (e.hp / (1 - e.armor) + e.maxHp * e.regen * 60) * e.atk * e.aps : 0;
var finalTerm = () => { const t = run.traits[FINAL], f = CONFIG.finalBoss, c = CONFIG.boss;
  return (f.hp * (t.hp || 1) / (1 - (t.armor || 0)) + f.hp * (t.hp || 1) * (t.regen || 0) * 60) * f.atk * (t.atk || 1) * c.aps * (t.aps || 1); };
function target() {
  const boss = enemies.find(e => e.boss && e.stage === Math.min(stage, FINAL)), b = buildings[stage];
  const stream = CONFIG.enemy.atk * enemyMul() * CONFIG.enemy.aps * 4;
  let t = bossTerm(boss) + (b ? b.hp * stream : 0);
  if (stage === FINAL - 1) t = Math.max(t, finalTerm());
  return K * t;
}
var FT = null, PREP = false;
var HOLD = () => setMode('hold');   // 공격하지 않을 때의 모드. 전선 비교: post에 "HOLD = () => setMode('front', 2); HOLD();"
var IDLE = () => {};   // 공격하지 않는 동안 0.5초마다 호출. SMART 참고
// 전선 봇: 여유 있으면(목표 전투력의 80% 이상, 체력 90% 이상) 전선 3단계, 체력 70% 미만이면 기지로 (덜 조심하면 농성보다 자주 짐)
var SMART = (maxP, tgt, hpFrac) => { if (hpFrac > 0.9 && maxP >= 0.8 * tgt) { if (mode !== 'front' || frontLv !== 2) setMode('front', 2); } else if (hpFrac < 0.7 && mode !== 'hold') setMode('hold'); };
// 전선 봇 2: 평소 전선 2단계, 인구가 차거나 지점의 적을 다 잡으면 본진으로 돌아와 합성 (본진 밖에선 합성이 안 돼서, 이게 없으면 인구가 찬 채로 멈춤)
// 사용: post에 "IDLE = FRONT2; IDLE();"
var FRONT2 = () => { const dr = stage >= FINAL || (spawned >= curStage().count && !enemies.some(e => !e.boss && !e.summoned)); if (!canSpawn() || dr) { if (mode !== 'hold') setMode('hold'); } else if (mode !== 'front' || frontLv !== 1) setMode('front', 1); };
// 이자 비교용: 지점을 넘기기 전 보유 목표 = SAVE × (이자 상한에 닿는 보유액). 0이면 예전처럼 바로 씀. 포션은 목표와 상관없이 씀
// 부대가 목표 전투력에 닿은 뒤부터만 쥔다(처음부터 쥐면 1번 지점에서 전부 짐: SAVE 0.5로 0/60)
// 사용: post에 "SAVE = 0.5;"
var SAVE = 0;
var ATTACK = false;   // true면 예전처럼 힘이 되면 총공격(dev 비교용)
// 자동 부활 등급: 이 순위 이상 유닛은 쓰러지면 미네랄을 내고 다시 일어남 (0 = 끔). 바꾸려면 post에 "autoPotion = 0;". 바꾸려면 post에 "autoPotion = 0;" (botStart가 먼저 AUTO_POTION을 넣음)
var AUTO_POTION = 1;
var reserve = () => stage < FINAL ? SAVE * curStage().boss.reward / CONFIG.interest.rate : 0;
function botStart(seed, consAll) {
  $('seedIn').value = seed; $('seedIn').oninput();
  pre.level = consAll ? CONFIG.constraints.length : 0;
  $('go').click(); auto.on = true; auto.upTo = 0; autoPotion = AUTO_POTION;
}
function botRun(maxSecs) {
  const dt = 0.1; let acc = 0;
  for (let s = 0; s < maxSecs; s += dt) {
    if (state === 'pick') { const btns = [...$('cards').children]; (btns.find(b => CARD_PRI.some(n => b.innerText.startsWith(n))) || btns[0]).click(); }
    if (state !== 'play') break;
    if (stage === FINAL && FT === null) FT = playTime;
    step(dt); acc += dt;
    if (acc < 0.5) continue; acc = 0;
    const maxP = power(true), curP = power(false), tgt = target();
    const hpFrac = units.length ? units.reduce((a, u) => a + u.hp, 0) / units.reduce((a, u) => a + u.maxHp, 0) : 1;
    const rsv = maxP >= tgt ? reserve() : 0;   // 이길 힘이 되면 그때부터 이자용으로 쥠
    const drained = stage >= FINAL || (spawned >= curStage().count && !enemies.some(e => !e.boss && !e.summoned));   // 이 지점의 적을 다 잡음 (더 벌 수 없음)
    if (mode === 'attack') {
      if (hpFrac < 0.55 && potionCost() > 0 && mineral >= potionCost()) { $('potion').disabled = false; $('potion').click(); }
      else if (hpFrac < 0.35 || curP < 0.3 * tgt) HOLD();
    } else if (hpFrac <= 0.85 && potionCost() > 0 && mineral >= potionCost() && (PREP || maxP >= tgt || drained)) { $('potion').disabled = false; $('potion').click(); }   // 자동 회복이 없어서 공격 전에 포션으로 채움
    else if ((PREP || maxP >= tgt || (drained && mineral < 10 + rsv)) && (hpFrac > (mode === 'front' ? 0.7 : 0.85) || (drained && mineral < potionCost()))) {   // 회복이 없으니 더 벌 수 없고 포션 살 돈도 없으면 다친 채로 도전   // 더 벌 수 없으면 모자라도 도전
      const pairs = [...Array(9).keys()].some(i => units.filter(u => u.grade === i + 1 && inBase(u)).length >= 2);
      if (pairs) PREP = true; else { PREP = false; if (ATTACK) setMode('attack'); }   // 디펜스 바탕(2026-11-30)부터 총공격 버튼이 없어 기본은 공격하지 않고 보스가 오기를 기다림   // 보스 전에 본진에서 1급까지 합친 뒤 공격 (합치면 전투력 추정이 내려가도 그대로 공격)
    }
    else IDLE(maxP, tgt, hpFrac);
    while (mineral - CONFIG.citizenCost >= rsv && buyCitizen()) {}
    auto.upTo = canSpawn() && !PREP ? 0 : 9;   // 평소엔 출전 기준 아래만 합성, 인구가 차거나 보스에 도전하기 전엔 1급까지
    const value = units.reduce((a, u) => a + 2 ** ((u.grade - 1) / 1.2), 0) * CONFIG.citizenCost;
    const groups = [...new Set(units.filter(u => u.grade >= 8).map(u => u.group))];
    let best = null; for (const [g, k] of [...groups.map(g => [g, 'atk']), ['all', 'def']]) { const lv = levels[g][k], w = UPG_W[g] ?? 1, c = upCostOf(g, k); if (w !== Infinity && lv < CONFIG.upgrades.maxLevel && (!best || c * w < best.c * best.w)) best = { g, k, c, w }; }
    if (best && mineral - best.c >= rsv && (best.c <= 0.08 * value || drained)) { mineral -= best.c; levels[best.g][best.k]++; }
  }
  return { t: +(playTime / 60).toFixed(1), state, stage, finalMin: FT === null ? null : +((playTime - FT) / 60).toFixed(1), trait: run.traits[FINAL].name };
}`;

async function pageHtml() {
  if (window.HTML) return window.HTML;
  const h = location.href;
  window.HTML = h.startsWith('data:') ? decodeURIComponent(h.slice(h.indexOf(',') + 1)) : await (await fetch(h)).text();
  return window.HTML;
}

// 한 판: 최대 120분(게임 시간). post = 시작 직후 iframe 안에서 실행할 코드 (후보 수치 적용용)
window.game = async (seed, cons, post = '') => {
  const f = document.createElement('iframe'); f.style.cssText = 'position:fixed;width:400px;height:400px;left:-9999px'; f.srcdoc = await pageHtml();
  const loaded = new Promise(r => f.onload = r); document.body.appendChild(f); await loaded;
  const w = f.contentWindow; w.eval(BOT); w.eval(`botStart(${JSON.stringify(seed)}, ${cons}); ${post}`);
  // 5분마다 확인: 적을 다 잡은 뒤 지점·미네랄·유닛 수가 그대로면 '막힘'(사람이면 재시작 = 패배)으로 끝냄
  let r, prev = null;
  for (let i = 0; i < 24; i++) { r = w.eval('botRun(300)'); if (r.state !== 'play') break;
    const key = w.eval(`(stage >= FINAL || (spawned >= curStage().count && !enemies.some(e => !e.boss && !e.summoned))) ? stage + ':' + Math.round(mineral / 50) + ':' + units.length + ':' + Math.round((enemies.find(e => e.boss && e.stage === stage) || {}).hp / 1000 || 0) : null`);
    if (key && key === prev) break; prev = key; }
  f.remove(); return r;
};

// n판 돌리고 요약: 클리어 수, 클리어 시간 중앙값(분), 패배 위치(시간초과 = 120분 동안 승부 안 남)
window.measure = async (n, cons, post = '') => {
  const rows = []; for (let i = 0; i < n; i++) rows.push(await game('S' + i, cons, post));
  const c = rows.filter(r => r.state === 'clear').map(r => r.t).sort((a, b) => a - b);
  const loss = {}; rows.filter(r => r.state !== 'clear').forEach(r => { const k = r.state === 'play' ? '막힘' : (r.stage === 5 ? '최종' : (r.stage + 1) + '번'); loss[k] = (loss[k] || 0) + 1; });
  return { 클리어: `${c.length}/${n}`, 시간중앙값: c.length ? c[Math.floor(c.length / 2)] : '-', 패배: loss, rows };
};

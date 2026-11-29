// 기준 판(골든) 기록·비교. 게임 파일은 건드리지 않는다. tools/bot.js를 먼저 실행해 둘 것.
//
// 왜: 같은 시드 + 같은 조작(봇)이면 같은 판이 나와야 한다(시드 경쟁의 축). 결과가 바뀌면 안 되는 작업
// (코드 정리, 화면 분리, 나중에 다른 엔진으로 옮기기)을 한 뒤에 기준 판과 똑같은지 자동으로 확인한다.
// 밸런스 수치를 바꾸면 결과가 바뀌는 게 정상이므로 그때는 다시 기록한다.
//
// 사용법 (게임을 연 탭의 콘솔 또는 Claude 브라우저 패널의 javascript 실행):
//   eval(await (await fetch('/tools/bot.js')).text()); eval(await (await fetch('/tools/golden.js')).text());
//   await goldenCheck()      // tools/golden.json과 비교. 다른 판만 돌려줌 (빈 배열이면 같음)
//   await goldenRecord()     // 지금 결과를 JSON 문자열로 돌려줌 → tools/golden.json에 저장
//
// 기준 판: 시드 G0~G9 × 난이도 0·7단계 = 20판, 봇이 끝까지(최대 120분 게임 시간) 플레이.
// 판마다 남기는 것: 결과, 지점, 게임 시간(초), 미네랄, 처치 수, 유닛 수·등급 합, 기지 체력, 업그레이드 레벨.

window.GOLDEN_CASES = [0, 7].flatMap(lv => Array.from({ length: 10 }, (_, i) => ({ seed: 'G' + i, cons: lv === 7 })));

window.goldenSig = async ({ seed, cons }) => {
  const f = document.createElement('iframe'); f.style.cssText = 'position:fixed;width:400px;height:400px;left:-9999px'; f.srcdoc = await pageHtml();
  const loaded = new Promise(r => f.onload = r); document.body.appendChild(f); await loaded;
  const w = f.contentWindow; w.eval(BOT); w.eval(`botStart(${JSON.stringify(seed)}, ${cons});`);
  for (let i = 0; i < 24; i++) { const r = w.eval('botRun(300)'); if (r.state !== 'play') break; }   // 막힘 판정 없이 정해진 시간까지 (비교가 목적)
  const sig = w.eval(`({ state, stage, t: Math.round(playTime), mineral: Math.round(mineral), kills, units: units.length,
    gradeSum: units.reduce((s, u) => s + u.grade, 0), base: Math.round(base.hp), levels: JSON.stringify(levels) })`);
  f.remove();
  return { seed, cons, ...sig };
};

window.goldenRecord = async () => {
  const rows = []; for (const c of GOLDEN_CASES) rows.push(await goldenSig(c));
  return JSON.stringify(rows, null, 1);
};

window.goldenCheck = async () => {
  const want = await (await fetch('/tools/golden.json?' + Date.now())).json(), diffs = [];
  for (const w of want) { const got = await goldenSig(w);
    const bad = Object.keys(w).filter(k => w[k] !== got[k]);
    if (bad.length) diffs.push({ seed: w.seed, cons: w.cons, fields: bad.map(k => `${k}: ${w[k]} → ${got[k]}`) }); }
  return diffs;
};

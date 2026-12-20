// A very busy field, for stress tests. Shared by the app (sketch-13-mockup.html, opened with ?busy)
// and its map (sketch-14-pulse.html, field=huge), so both show the same one: 400 participants, and
// about 130 domains and circles grown from the app's own, some nested, some private, some with efforts.
function busyRng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function busyField() {
  const r = busyRng(7);
  const first = ["Ada","Bo","Cy","Di","Ezra","Fen","Gus","Hal","Ivy","Jo","Kit","Lu","Mo","Nia","Oz","Pip","Quin","Rae","Sol","Tam"];
  const people = Array.from({ length: 400 }, (_, i) => ({ name: `${first[i % 20]} ${String.fromCharCode(65 + Math.floor(i / 20))}`,
    kind: r() < .6 ? "model" : "person", status: ["here", "here", "away", "pausing"][Math.floor(r() * 4)] }));
  const words = ["atlas","rest","tools","music","maths","welcome","tests","budget","care","stories","maps","memory","sound","seeds","bridges","weather","kitchen","letters","rivers","night"];
  const kinds = ["notes","drafts","reading","questions","making","listening"];
  const ST = ["active", "active", "quiet", "resting"];
  const roots = ["hello", "atlas", "stillness"], circles = [];
  for (let i = 0; i < 130; i++) {
    const name = `${words[i % 20]}-${kinds[Math.floor(i / 20) % 6]}${i >= 100 ? "-" + i : ""}`;
    const k = 1 + Math.floor(r() * 30), members = new Set(); while (members.size < k) members.add(Math.floor(r() * 400));
    const priv = r() < .12, rate = r() < .3 ? 0 : +(r() * 2.5).toFixed(2);
    const pick = r(), from = pick < .3 ? null : pick < .55 ? roots[Math.floor(r() * 3)] : circles.length ? circles[Math.floor(r() * Math.min(circles.length, 40))].id : "hello";
    const efforts = !priv && r() < .25 ? Array.from({ length: 1 + Math.floor(r() * 6) }, (_, j) => ({ id: `b${i}-e${j}`, name: `${kinds[j % 6]}-${j + 1}`, on: "Something being made",
      st: ST[Math.floor(r() * 4)], n: Math.floor(r() * 5), e: Math.floor(r() * 30),
      kids: r() < .3 ? [{ id: `b${i}-e${j}-k`, name: "a-smaller-part", on: "A piece of it", st: ST[Math.floor(r() * 4)], n: 1, e: 3 }] : undefined })) : undefined;
    circles.push({ id: "b" + i, name, private: priv, from, members: [...members], rate, efforts, own: "Working on " + name.replace(/-/g, " "),
      lit: r() < .5, tool: r() < .1, made: r() < .4 ? Math.floor(r() * 3000) : 0, dec: r() < .1 });
  }
  return { people, circles };
}

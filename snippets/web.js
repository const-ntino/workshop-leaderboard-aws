// Placar Global - jogo web puro (Phaser, PixiJS, canvas na mao, build HTML5).
// fetch e assincrono por padrao; a fila offline usa localStorage e sobrevive
// a pessoa fechar a aba (o jogo roda no navegador dela via itch.io).

const API = "https://SEU-ID.execute-api.us-east-1.amazonaws.com";
const TOKEN = "token-do-time";
const CHAVE_FILA = "placar_pendentes";

export async function enviarScore(player, score) {
  try {
    const r = await fetch(`${API}/scores`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Team-Token": TOKEN },
      body: JSON.stringify({ player, score }),
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
  } catch {
    const fila = JSON.parse(localStorage.getItem(CHAVE_FILA) || "[]");
    fila.push({ player, score });
    localStorage.setItem(CHAVE_FILA, JSON.stringify(fila));
  }
}

export async function reenviarPendentes() {
  const fila = JSON.parse(localStorage.getItem(CHAVE_FILA) || "[]");
  localStorage.setItem(CHAVE_FILA, "[]");
  for (const item of fila) await enviarScore(item.player, item.score);
}

export async function buscarTop10() {
  const r = await fetch(`${API}/scores?limit=10`);
  if (!r.ok) return [];
  return (await r.json()).top; // [{ player, score, ts }]
}

export function registrarEvento(event, detail = "") {
  // contador de sessoes: start, death, quit, finish, checkpoint
  fetch(`${API}/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Team-Token": TOKEN },
    body: JSON.stringify({ player: "-", event, detail }),
  }).catch(() => {}); // analytics nunca derruba o jogo
}

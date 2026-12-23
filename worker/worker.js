// Foto -> 3D automatico (sem tokens do Bruce)
// Worker fino: guarda a chave gratuita do three.ws como SECRET e faz proxy
// apenas das rotas gratis do Forge. Tier forcado "standard" (gratis);
// "high"/pagamento/carteira nunca sao repassados.
const ORIGENS = new Set([
  "https://modelo-3d-tiago.pages.dev",
  "http://localhost:8788",
  "http://127.0.0.1:8788",
]);
const BASE = "https://three.ws";
// Pagina embutida na publicacao (scripts/publicar_worker.py injeta o base64
// de site/index.html aqui). Assim o proprio Worker serve a tela + a API.
const PAGINA_B64 = "__PAGINA_B64__";

function cors(req) {
  const o = req.headers.get("Origin") || "";
  return {
    "Access-Control-Allow-Origin": ORIGENS.has(o) ? o : "https://modelo-3d-tiago.pages.dev",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "content-type,x-pin",
    "Vary": "Origin",
  };
}
function json(req, obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", ...cors(req) },
  });
}

async function forge(req, env, path, init = {}) {
  const r = await fetch(BASE + path, {
    ...init,
    headers: {
      "content-type": "application/json",
      authorization: `Bearer ${env.THREE_WS_API_KEY}`,
      ...(init.headers || {}),
    },
  });
  const texto = await r.text();
  let dados;
  try { dados = JSON.parse(texto); } catch { dados = { erro: texto.slice(0, 300) }; }
  return json(req, dados, r.status);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (req.method === "OPTIONS") return new Response(null, { headers: cors(req) });

    if ((url.pathname === "/" || url.pathname === "/index.html") && PAGINA_B64.length > 100) {
      const bytes = Uint8Array.from(atob(PAGINA_B64), (c) => c.charCodeAt(0));
      return new Response(bytes, { headers: { "content-type": "text/html; charset=utf-8" } });
    }

    if (url.pathname === "/saude") {
      return json(req, {
        ok: true,
        servico: "foto-3d-automatico",
        chave_configurada: Boolean(env.THREE_WS_API_KEY),
        pin_configurado: Boolean(env.PIN),
        tier: "standard (gratis)",
      });
    }

    if (!env.THREE_WS_API_KEY) {
      return json(req, {
        error: "chave_pendente",
        message: "Falta a chave gratuita do three.ws no secret THREE_WS_API_KEY deste Worker (dashboard/api-keys da conta tiagorafael831).",
      }, 503);
    }
    if (env.PIN && req.headers.get("x-pin") !== env.PIN) {
      return json(req, { error: "pin_invalido", message: "PIN errado." }, 401);
    }

    // 1) URL assinada para subir a foto direto ao storage do three.ws
    if (url.pathname === "/api/upload-url" && req.method === "POST") {
      const corpo = await req.json().catch(() => ({}));
      const tipo = String(corpo.content_type || "");
      if (!/^image\/(jpeg|png|webp)$/.test(tipo)) {
        return json(req, { error: "tipo_invalido", message: "Envie JPG, PNG ou WebP." }, 400);
      }
      const tamanho = Number(corpo.size_bytes || 0);
      if (!tamanho || tamanho > 8 * 1024 * 1024) {
        return json(req, { error: "tamanho_invalido", message: "Foto ate 8 MB." }, 400);
      }
      return forge(req, env, "/api/forge-upload", {
        method: "POST",
        body: JSON.stringify({ content_type: tipo, size_bytes: tamanho }),
      });
    }

    // 2) Gerar (so tier gratis, sem backend pago, sem carteira)
    if (url.pathname === "/api/gerar" && req.method === "POST") {
      const corpo = await req.json().catch(() => ({}));
      const imagens = Array.isArray(corpo.image_urls) ? corpo.image_urls.slice(0, 6) : [];
      if (!imagens.length || imagens.some((u) => !/^https:\/\//.test(String(u)))) {
        return json(req, { error: "sem_imagem", message: "Falta a URL publica da foto." }, 400);
      }
      return forge(req, env, "/api/forge", {
        method: "POST",
        body: JSON.stringify({
          image_urls: imagens.map(String),
          tier: "standard",
          ...(corpo.skip_validation ? { skip_validation: true } : {}),
        }),
      });
    }

    // 3) Status do job
    if (url.pathname === "/api/status" && req.method === "GET") {
      const job = url.searchParams.get("job") || "";
      if (!/^[A-Za-z0-9._-]{3,128}$/.test(job)) {
        return json(req, { error: "job_invalido" }, 400);
      }
      return forge(req, env, `/api/forge?job=${encodeURIComponent(job)}`);
    }

    return json(req, { error: "rota_nao_encontrada" }, 404);
  },
};

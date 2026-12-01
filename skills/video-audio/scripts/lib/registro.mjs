// Registros do projeto: plano/custo.json (gasto real) e licencas.md (fontes externas). Idempotentes.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

const hoje = () => new Date().toISOString().slice(0, 10);
const arred = (x) => Math.round(x * 1e6) / 1e6;

function lerCusto(projeto) {
  const f = join(resolve(projeto), "plano", "custo.json");
  const c = existsSync(f) ? JSON.parse(readFileSync(f, "utf8")) : { moeda: "USD", conferido_em: hoje(), itens: [] };
  c.itens = c.itens || [];
  return { f, c };
}

function gravarCusto(f, c) {
  c.moeda = c.moeda || "USD";
  c.conferido_em = hoje();
  c.total_estimado = arred(c.itens.filter((i) => i.real !== true).reduce((s, i) => s + (i.total || 0), 0));
  c.total_real = arred(c.itens.filter((i) => i.real === true).reduce((s, i) => s + (i.total || 0), 0));
  mkdirSync(dirname(f), { recursive: true });
  writeFileSync(f, JSON.stringify(c, null, 2) + "\n");
  return c;
}

/** Estimativa da etapa (`real: false`): um item por etapa, substituído a cada chamada; itens de outras etapas ficam.
 *  Tudo grátis (total 0): não cria `custo.json`; se já existir, só tira a estimativa antiga da etapa. */
export function registrarEstimativa(projeto, { etapa, servico, quantidade, unidade, total }) {
  const { f, c } = lerCusto(projeto);
  if (!(total > 0) && !existsSync(f)) return c;
  c.itens = c.itens.filter((i) => !(i.real !== true && i.etapa === etapa && i.unidade === unidade)); // narração (caracteres) e música (faixa) convivem
  if (total > 0) c.itens.push({ etapa, servico, quantidade, unidade, preco_unit: quantidade ? arred(total / quantidade) : 0, total: arred(total), real: false });
  return gravarCusto(f, c);
}

/** Soma o gasto efetivo num item `real: true` (mesma etapa, serviço e unidade) e refaz os totais. */
export function registrarCusto(projeto, { etapa, servico, quantidade, unidade, total }) {
  const { f, c } = lerCusto(projeto);
  let it = c.itens.find((i) => i.real === true && i.etapa === etapa && i.servico === servico && i.unidade === unidade);
  if (!it) { it = { etapa, servico, quantidade: 0, unidade, preco_unit: 0, total: 0, real: true }; c.itens.push(it); }
  it.quantidade += quantidade;
  it.total = arred(it.total + total);
  it.preco_unit = it.quantidade ? arred(it.total / it.quantidade) : 0;
  return gravarCusto(f, c);
}

/** Uma linha por arquivo externo: `- <caminho>: <licença> — <fonte>`; o mesmo caminho substitui a linha. */
export function registrarLicenca(projeto, caminho, licenca, fonte) {
  const f = join(resolve(projeto), "licencas.md");
  const linhas = existsSync(f) ? readFileSync(f, "utf8").split("\n").filter(Boolean) : [];
  const nova = `- ${caminho}: ${licenca} — ${fonte}`;
  const i = linhas.findIndex((l) => l.startsWith(`- ${caminho}:`));
  if (i >= 0) linhas[i] = nova; else linhas.push(nova);
  writeFileSync(f, linhas.join("\n") + "\n");
}

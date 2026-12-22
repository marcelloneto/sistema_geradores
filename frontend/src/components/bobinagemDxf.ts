import type { BobinagemVisualSecao, EnchimentoRanhura } from "./BobinagemSecaoSvg";

const RAIO_CANTO_MM = 0.25;
const COR_DXF = {
  cobre: 7,
  fabrica: 30,
  entre_espiras: 3,
  transposicao: 6,
  entre_colunas: 4,
  principal: 5,
} as const;

function numeroDxf(valor: number): string {
  if (!Number.isFinite(valor)) throw new Error("A secao contem uma coordenada invalida.");
  const arredondado = Math.round(valor * 1e8) / 1e8;
  return arredondado === 0 ? "0" : String(arredondado);
}

function linha(x1: number, y1: number, x2: number, y2: number, cor: number): string {
  return [
    "0", "LINE", "8", "0", "62", String(cor),
    "10", numeroDxf(x1), "20", numeroDxf(y1), "30", "0",
    "11", numeroDxf(x2), "21", numeroDxf(y2), "31", "0",
  ].join("\r\n") + "\r\n";
}

function arco(cx: number, cy: number, raio: number, inicio: number, fim: number, cor: number): string {
  return [
    "0", "ARC", "8", "0", "62", String(cor),
    "10", numeroDxf(cx), "20", numeroDxf(cy), "30", "0",
    "40", numeroDxf(raio), "50", String(inicio), "51", String(fim),
  ].join("\r\n") + "\r\n";
}

function contornoArredondado(
  x: number,
  y: number,
  largura: number,
  altura: number,
  raioSolicitado: number,
  cor: number,
): string {
  if (![x, y, largura, altura].every(Number.isFinite) || largura <= 0 || altura <= 0) {
    throw new Error("A secao contem um contorno com dimensoes invalidas.");
  }
  const limiteRaio = Math.min(largura / 2, altura / 2);
  if (raioSolicitado > limiteRaio + 0.000001) {
    throw new Error("O raio especificado nao cabe nas dimensoes do contorno desta secao.");
  }
  const raio = Math.max(0, Math.min(raioSolicitado, limiteRaio));
  if (raio === 0) {
    return linha(x, y, x + largura, y, cor)
      + linha(x + largura, y, x + largura, y + altura, cor)
      + linha(x + largura, y + altura, x, y + altura, cor)
      + linha(x, y + altura, x, y, cor);
  }
  return linha(x + raio, y, x + largura - raio, y, cor)
    + arco(x + largura - raio, y + raio, raio, 270, 360, cor)
    + linha(x + largura, y + raio, x + largura, y + altura - raio, cor)
    + arco(x + largura - raio, y + altura - raio, raio, 0, 90, cor)
    + linha(x + largura - raio, y + altura, x + raio, y + altura, cor)
    + arco(x + raio, y + altura - raio, raio, 90, 180, cor)
    + linha(x, y + altura - raio, x, y + raio, cor)
    + arco(x + raio, y + raio, raio, 180, 270, cor);
}

function contornoRetangular(
  x: number,
  y: number,
  largura: number,
  altura: number,
  cor: number,
): string {
  return linha(x, y, x + largura, y, cor)
    + linha(x + largura, y, x + largura, y + altura, cor)
    + linha(x + largura, y + altura, x, y + altura, cor)
    + linha(x, y + altura, x, y, cor);
}

function gerarEntidades(secao: BobinagemVisualSecao): string {
  const entidades: string[] = [];
  if (secao.condutores.length > 20000) {
    throw new Error("O DXF suporta ate 20.000 condutores por secao; reduza a quantidade de espiras.");
  }
  const condutor = secao.condutor;
  if (!condutor) throw new Error("Nao ha dimensoes do condutor para exportar esta secao.");

  for (const item of secao.condutores) {
    if (item.copper_width < RAIO_CANTO_MM * 2 || item.copper_height < RAIO_CANTO_MM * 2) {
      throw new Error("O raio de 0,25 mm exige cobre com pelo menos 0,50 mm de largura e altura.");
    }
    const folgaFabrica = Math.max(0, Math.min(
      (item.width - item.copper_width) / 2,
      (item.height - item.copper_height) / 2,
    ));
    if (folgaFabrica > 0.000001) {
      entidades.push(contornoArredondado(
        item.x,
        item.y,
        item.width,
        item.height,
        RAIO_CANTO_MM + folgaFabrica,
        COR_DXF.fabrica,
      ));
    }
    entidades.push(contornoArredondado(
      item.copper_x,
      item.copper_y,
      item.copper_width,
      item.copper_height,
      RAIO_CANTO_MM,
      COR_DXF.cobre,
    ));
  }

  for (const isolacao of secao.isolacoes) {
    if (isolacao.width <= 0 || isolacao.height <= 0) continue;
    entidades.push(contornoRetangular(
      isolacao.x,
      isolacao.y,
      isolacao.width,
      isolacao.height,
      COR_DXF[isolacao.tipo],
    ));
  }

  const envelope = secao.envelope;
  if (secao.isolacao_principal && envelope) {
    const raioInterno = RAIO_CANTO_MM;
    const raioExterno = RAIO_CANTO_MM + Math.max(0, secao.paredes_mm);
    entidades.push(contornoArredondado(
      envelope.inner_x,
      envelope.inner_y,
      envelope.inner_width,
      envelope.inner_height,
      raioInterno,
      COR_DXF.principal,
    ));
    entidades.push(contornoArredondado(
      envelope.x,
      envelope.y,
      envelope.width,
      envelope.height,
      raioExterno,
      COR_DXF.principal,
    ));
  }
  return entidades.join("");
}

export function gerarDxfBobinagem(secao: BobinagemVisualSecao): string {
  if (!secao.valido || !secao.envelope) {
    throw new Error(secao.aviso || "A geometria da se\u00e7\u00e3o n\u00e3o est\u00e1 v\u00e1lida para exporta\u00e7\u00e3o.");
  }
  const tabelas = [
    "0", "SECTION", "2", "TABLES",
    "0", "TABLE", "2", "LTYPE", "70", "1",
    "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0",
    "0", "ENDTAB",
    "0", "TABLE", "2", "LAYER", "70", "1",
    "0", "LAYER", "2", "0", "70", "0", "62", "7", "6", "CONTINUOUS",
    "0", "ENDTAB", "0", "ENDSEC",
  ].join("\r\n") + "\r\n";
  return [
    "0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC", "",
    tabelas,
    "0\r\nSECTION\r\n2\r\nENTITIES\r\n",
    gerarEntidades(secao),
    "0\r\nENDSEC\r\n0\r\nEOF\r\n",
  ].join("");
}

function nomeArquivo(secao: BobinagemVisualSecao): string {
  const base = secao.tipo_construcao === "multiespiras"
    ? `bobina_multiespiras_${secao.espiras ?? 0}_espiras`
    : `barra_roebel_${secao.tipo_construcao ?? "simples"}_${secao.posicao}`;
  return base.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-zA-Z0-9_-]+/g, "_") + "_r025mm.dxf";
}

export function baixarDxfBobinagem(secao: BobinagemVisualSecao): void {
  const arquivo = new Blob([gerarDxfBobinagem(secao)], { type: "application/dxf;charset=utf-8" });
  const url = URL.createObjectURL(arquivo);
  const link = document.createElement("a");
  link.href = url;
  link.download = nomeArquivo(secao);
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}


function deslocarEntidades(entidades: string, dx: number, dy: number): string {
  const linhas = entidades.split(/\r?\n/);
  for (let i = 0; i + 1 < linhas.length; i += 2) {
    const codigo = linhas[i].trim();
    const valor = Number(linhas[i + 1]);
    if (!Number.isFinite(valor)) continue;
    if (codigo === "10" || codigo === "11") linhas[i + 1] = numeroDxf(valor + dx);
    if (codigo === "20" || codigo === "21") linhas[i + 1] = numeroDxf(valor + dy);
  }
  return linhas.join("\r\n");
}

function retanguloDxf(x: number, y: number, w: number, h: number, cor: number): string {
  return linha(x, y, x + w, y, cor)
    + linha(x + w, y, x + w, y + h, cor)
    + linha(x + w, y + h, x, y + h, cor)
    + linha(x, y + h, x, y, cor);
}

function espelharVerticalDxf(entidades: string, altura: number): string {
  const linhas = entidades.split(/\r?\n/);
  let anguloInicio: number | null = null;
  let indiceInicio = -1;
  for (let i = 0; i + 1 < linhas.length; i += 2) {
    const codigo = linhas[i].trim();
    const valor = Number(linhas[i + 1]);
    if (!Number.isFinite(valor)) continue;
    if (codigo === "20" || codigo === "21") linhas[i + 1] = numeroDxf(altura - valor);
    if (codigo === "50") { anguloInicio = valor; indiceInicio = i + 1; }
    if (codigo === "51" && anguloInicio !== null) {
      const normalizar = (n: number) => ((n % 360) + 360) % 360;
      const fimOriginal = valor;
      linhas[indiceInicio] = numeroDxf(normalizar(360 - fimOriginal));
      linhas[i + 1] = numeroDxf(normalizar(360 - anguloInicio));
      anguloInicio = null;
      indiceInicio = -1;
    }
  }
  return linhas.join("\r\n");
}

function gerarEntidadesEnchimento(dados: EnchimentoRanhura): string {
  if (!dados.valido || !dados.cunha || !dados.componentes) {
    throw new Error(dados.aviso || "O enchimento nao possui geometria valida.");
  }
  const entidades: string[] = [];
  const largura = dados.largura_mm || 0;
  const altura = dados.altura_total_mm || 0;
  const contorno = dados.contorno_ranhura || [];
  if (contorno.length > 1) {
    for (let i = 0; i < contorno.length - 1; i++) {
      const atual = contorno[i];
      const proximo = contorno[i + 1];
      entidades.push(linha(atual.x, atual.y, proximo.x, proximo.y, 8));
    }
  } else {
    entidades.push(linha(0, 0, 0, altura, 8));
    entidades.push(linha(0, altura, largura, altura, 8));
    entidades.push(linha(largura, altura, largura, 0, 8));
  }

  const cunha = dados.cunha;
  if (cunha.tipo === "oblongo") {
    entidades.push(contornoArredondado(cunha.x_mm, cunha.y_mm, cunha.largura_mm, cunha.altura_mm, cunha.raio_mm, 6));
  } else {
    if (cunha.pontos.length < 3) throw new Error("A forma da cunha esta incompleta.");
    for (let i = 0; i < cunha.pontos.length; i++) {
      const atual = cunha.pontos[i];
      const proximo = cunha.pontos[(i + 1) % cunha.pontos.length];
      entidades.push(linha(atual.x, atual.y, proximo.x, proximo.y, 6));
    }
  }

  for (const componente of dados.componentes) {
    if (componente.tipo === "calco") {
      entidades.push(retanguloDxf(componente.x_mm, componente.y_mm, componente.largura_mm, componente.altura_desenho_mm, 2));
    } else if (componente.secao) {
      entidades.push(deslocarEntidades(gerarEntidades(componente.secao), componente.x_mm, componente.y_mm));
    }
  }
  return espelharVerticalDxf(entidades.join(""), altura);
}

export function gerarDxfEnchimentoRanhura(dados: EnchimentoRanhura): string {
  const tabelas = [
    "0", "SECTION", "2", "TABLES",
    "0", "TABLE", "2", "LTYPE", "70", "1",
    "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0",
    "0", "ENDTAB",
    "0", "TABLE", "2", "LAYER", "70", "1",
    "0", "LAYER", "2", "0", "70", "0", "62", "7", "6", "CONTINUOUS",
    "0", "ENDTAB", "0", "ENDSEC",
  ].join("\r\n") + "\r\n";
  return [
    "0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC", "",
    tabelas,
    "0\r\nSECTION\r\n2\r\nENTITIES\r\n",
    gerarEntidadesEnchimento(dados),
    "0\r\nENDSEC\r\n0\r\nEOF\r\n",
  ].join("");
}

export function nomeArquivoEnchimentoRanhura(dados: EnchimentoRanhura, agora: Date = new Date()): string {
  const ano = agora.getFullYear();
  const mes = String(agora.getMonth() + 1).padStart(2, "0");
  const dia = String(agora.getDate()).padStart(2, "0");
  const data = `${ano}-${mes}-${dia}`;
  const maquinaBruta = String(dados.maquina_nome || "").trim();
  const maquinaLimpa = maquinaBruta
    .replace(/[\\/:*?"<>|]+/g, "-")
    .replace(/\s+/g, " ")
    .trim();
  return maquinaLimpa
    ? `enchimento de ranhura - ${maquinaLimpa} - ${data}.dxf`
    : `enchimento de ranhura - ${data}.dxf`;
}

export function baixarDxfEnchimentoRanhura(dados: EnchimentoRanhura): void {
  const arquivo = new Blob([gerarDxfEnchimentoRanhura(dados)], { type: "application/dxf;charset=utf-8" });
  const url = URL.createObjectURL(arquivo);
  const link = document.createElement("a");
  link.href = url;
  link.download = nomeArquivoEnchimentoRanhura(dados);
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

const matriz = document.querySelector("#mapa-medidas");

if (matriz) {
    const modelos = JSON.parse(matriz.textContent);
    const detalhes = JSON.parse(document.querySelector("#detalhes-medidas").textContent);
    const reserva = document.querySelector("#medidas-nao-exibidas");
    const campos = new Map(
        [...document.querySelectorAll("[data-medida]")].map((campo) => [campo.dataset.medida, campo])
    );
    const secoes = [...document.querySelectorAll("[data-secao-medidas]")];
    const seletores = [...document.querySelectorAll("input[data-modelo]")];

    for (const bloco of campos.values()) {
        const entrada = bloco.querySelector("input[data-referencia-editavel]");
        if (entrada) entrada.addEventListener("input", () => { entrada.dataset.editado = "true"; });
    }

    function distribuirMedidas(atualizarReferencias = false) {
        const selecionados = new Set(seletores.filter((opcao) => opcao.checked).map((opcao) => opcao.dataset.modelo));
        const mostrados = new Set();

        for (const secao of secoes) {
            const modelo = secao.dataset.secaoMedidas;
            secao.hidden = !selecionados.has(modelo);
            if (secao.hidden) continue;

            const grupos = new Map(
                [...secao.querySelectorAll("[data-grupo-medidas]")].map((grupo) => [grupo.dataset.grupoMedidas, grupo])
            );
            for (const [nome, grupo] of Object.entries(modelos[modelo])) {
                if (mostrados.has(nome)) continue;
                const bloco = campos.get(nome);
                const medida = detalhes[modelo][nome];
                bloco.querySelector("label").textContent = medida.rotulo;
                const entrada = bloco.querySelector("input[data-referencia-editavel]");
                if (atualizarReferencias && entrada && !entrada.dataset.editado) {
                    entrada.value = medida.referencia;
                }
                grupos.get(grupo).querySelector(".campos").append(bloco);
                mostrados.add(nome);
            }
        }
        for (const [nome, campo] of campos) {
            const ativo = mostrados.has(nome);
            campo.querySelector("input").disabled = !ativo;
            if (!ativo) reserva.append(campo);
        }
        for (const secao of secoes) {
            const grupos = [...secao.querySelectorAll("[data-grupo-medidas]")];
            for (const grupo of grupos) {
                grupo.hidden = !grupo.querySelector("[data-medida]");
            }
            secao.querySelector("[data-medidas-compartilhadas]").hidden = grupos.some((grupo) => !grupo.hidden);
        }
    }

    for (const seletor of seletores) {
        seletor.addEventListener("change", () => distribuirMedidas(true));
    }
    distribuirMedidas();
}

const dadosDesenhos = document.querySelector("#desenhos-solidworks");

if (dadosDesenhos) {
    const desenhos = JSON.parse(dadosDesenhos.textContent);
    const propriedadesDoDesenho = {
        titulo_1: "titulo_1",
        titulo_2: "titulo_2",
        titulo_3: "titulo_3",
        quantidade: "quantidade",
        codigo_desenho: "codigo",
        codigo_cliente: "codigo_cliente",
    };

    for (const modelo of document.querySelectorAll("[data-modelo]")) {
        const nome = modelo.querySelector("[data-nome-arquivo]");
        const seletores = [...modelo.querySelectorAll("[data-desenho]")];

        const sugerirNome = () => {
            const selecionados = new Set(seletores.map((seletor) => seletor.value).filter(Boolean));
            const [id] = selecionados;
            nome.placeholder = selecionados.size === 1 ? desenhos[id].nome : nome.dataset.nomeArquivo;
        };

        for (const seletor of seletores) {
            const bloco = seletor.closest("[data-configuracao]");
            const codigo = bloco.querySelector('[data-propriedade="codigo_desenho"]');
            codigo.readOnly = Boolean(seletor.value);
            seletor.addEventListener("change", () => {
                const desenho = desenhos[seletor.value];
                if (desenho) {
                    bloco.querySelector('[data-propriedade="preencher"]').checked = true;
                    for (const [campo, chave] of Object.entries(propriedadesDoDesenho)) {
                        bloco.querySelector(`[data-propriedade="${campo}"]`).value = desenho[chave] ?? "";
                    }
                } else {
                    codigo.value = "";
                }
                codigo.readOnly = Boolean(desenho);
                sugerirNome();
            });
        }
        sugerirNome();
    }
}

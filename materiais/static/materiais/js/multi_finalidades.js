(function () {
    function getRotulosMap(select) {
        const map = new Map();
        Array.from(select.options).forEach((opt) => {
            if (opt.value) map.set(opt.value, opt.textContent.trim());
        });
        return map;
    }

    function lerSelecionados(hiddenInput) {
        try {
            const parsed = JSON.parse(hiddenInput.value || "[]");
            return Array.isArray(parsed) ? parsed : [];
        } catch (e) {
            return [];
        }
    }

    function sincronizarContainer(container) {
        const hiddenInput = container.querySelector(".multi-finalidades-hidden");
        const select = container.querySelector(".multi-finalidades-select");
        const addBtn = container.querySelector(".multi-finalidades-add-btn");
        const tagsBox = container.querySelector(".multi-finalidades-tags");
        const hint = container.querySelector(".multi-finalidades-hint");
        if (!hiddenInput || !select || !addBtn || !tagsBox) return;

        const rotulosMap = getRotulosMap(select);
        const selecionados = lerSelecionados(hiddenInput);
        hiddenInput.value = JSON.stringify(selecionados);

        let disponiveis = 0;
        Array.from(select.options).forEach((opt) => {
            if (!opt.value) return;
            const jaEscolhido = selecionados.includes(opt.value);
            opt.hidden = jaEscolhido;
            opt.disabled = jaEscolhido;
            if (!jaEscolhido) disponiveis++;
        });

        select.value = "";
        select.disabled = disponiveis === 0;
        addBtn.disabled = true;

        if (select.options.length > 0) {
            if (disponiveis === 0) {
                select.options[0].textContent = "Todas as finalidades foram selecionadas";
            } else {
                select.options[0].textContent =
                    selecionados.length > 0
                        ? "Adicionar outra finalidade (opcional)..."
                        : "Selecione uma finalidade...";
            }
        }

        tagsBox.innerHTML = "";
        selecionados.forEach((valor) => {
            const rotulo = rotulosMap.get(valor) || valor;
            const badge = document.createElement("span");
            badge.className =
                "badge bg-primary-subtle text-primary-emphasis border border-primary-subtle d-inline-flex align-items-center gap-2 py-2 px-3";
            badge.innerHTML = `
                <span>${rotulo}</span>
                <button type="button" class="btn-close" data-remove-valor="${valor}" style="font-size: 0.65rem;" aria-label="Remover"></button>
            `;
            tagsBox.appendChild(badge);
        });

        if (hint) {
            hint.style.display = disponiveis === 0 ? "none" : "block";
        }
    }

    function inicializarTodos() {
        document.querySelectorAll(".multi-finalidades-container").forEach(sincronizarContainer);
    }

    // Listeners em fase de captura: o painel lateral (React) chama stopPropagation()
    // nos cliques, o que impediria handlers delegados em fase de bubbling no document.
    document.addEventListener("change", function (e) {
        if (!e.target.classList || !e.target.classList.contains("multi-finalidades-select")) return;
        const container = e.target.closest(".multi-finalidades-container");
        const addBtn = container && container.querySelector(".multi-finalidades-add-btn");
        if (addBtn) addBtn.disabled = !e.target.value;
    }, true);

    document.addEventListener("click", function (e) {
        const addBtn = e.target.closest(".multi-finalidades-add-btn");
        if (addBtn) {
            const container = addBtn.closest(".multi-finalidades-container");
            const select = container.querySelector(".multi-finalidades-select");
            const hiddenInput = container.querySelector(".multi-finalidades-hidden");
            const val = select.value;
            if (!val) return;

            const selecionados = lerSelecionados(hiddenInput);
            if (!selecionados.includes(val)) {
                selecionados.push(val);
                hiddenInput.value = JSON.stringify(selecionados);
            }
            sincronizarContainer(container);
            return;
        }

        const removeBtn = e.target.closest(".multi-finalidades-tags .btn-close");
        if (removeBtn) {
            const container = removeBtn.closest(".multi-finalidades-container");
            const hiddenInput = container.querySelector(".multi-finalidades-hidden");
            const valRemover = removeBtn.dataset.removeValor;
            const selecionados = lerSelecionados(hiddenInput).filter((v) => v !== valRemover);
            hiddenInput.value = JSON.stringify(selecionados);
            sincronizarContainer(container);
        }
    }, true);

    document.addEventListener("DOMContentLoaded", inicializarTodos);
    window.initMultiFinalidades = inicializarTodos;
})();
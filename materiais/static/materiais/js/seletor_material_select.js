(function () {
    function normalizarTexto(texto) {
        return String(texto || '')
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .toLowerCase()
            .replace(/(\d),(\d)/g, '$1.$2')
            .replace(/(\d)\s*[x×]\s*(\d)/g, '$1 x $2')
            .replace(/×/g, ' x ')
            .replace(/\s+/g, ' ')
            .trim();
    }

    function tokenizar(consulta) {
        var norm = normalizarTexto(consulta);
        if (!norm) return [];
        var brutos = norm.split(' ');
        var tokens = [];
        for (var i = 0; i < brutos.length; i++) {
            var tok = brutos[i];
            if (!tok) continue;
            if (tok === 'x') {
                var antNum = i > 0 && /\d$/.test(brutos[i - 1]);
                var proxNum = i + 1 < brutos.length && /^\d/.test(brutos[i + 1]);
                if (antNum && proxNum) continue;
            }
            if (/^\d+\.\d+$/.test(tok)) {
                tok = tok.replace(/0+$/, '').replace(/\.$/, '') || '0';
            }
            tokens.push(tok);
        }
        return tokens;
    }

    function inicializarSelect(select) {
        if (!select || select.dataset.seletorMaterialInit === '1') return null;
        select.dataset.seletorMaterialInit = '1';

        var wrapper = document.createElement('div');
        wrapper.className = 'position-relative js-seletor-material-wrap';
        select.parentNode.insertBefore(wrapper, select);
        wrapper.appendChild(select);
        select.classList.add('d-none');

        var inputGroup = document.createElement('div');
        inputGroup.className = 'input-group input-group-sm';

        var input = document.createElement('input');
        input.type = 'text';
        input.className = 'form-control form-control-sm';
        input.placeholder = 'Buscar componente por nome ou código...';
        input.autocomplete = 'off';

        var btnLimpar = document.createElement('button');
        btnLimpar.type = 'button';
        btnLimpar.className = 'btn btn-outline-secondary btn-sm';
        btnLimpar.title = 'Limpar seleção';
        btnLimpar.textContent = '×';

        inputGroup.appendChild(input);
        inputGroup.appendChild(btnLimpar);
        wrapper.appendChild(inputGroup);

        var dropdown = document.createElement('div');
        dropdown.className = 'list-group position-absolute w-100 shadow-sm d-none';
        dropdown.style.zIndex = '1060';
        dropdown.style.maxHeight = '220px';
        dropdown.style.overflowY = 'auto';
        wrapper.appendChild(dropdown);

        var indiceAtivo = -1;
        var visiveis = [];

        function lerOpcoes() {
            var lista = [];
            for (var i = 0; i < select.options.length; i++) {
                var opt = select.options[i];
                if (!opt.value) continue;
                lista.push({
                    value: opt.value,
                    label: opt.textContent || '',
                    norm: normalizarTexto(opt.textContent || ''),
                });
            }
            return lista;
        }

        function sincronizarTextoAtual() {
            var sel = select.options[select.selectedIndex];
            input.value = sel && sel.value ? (sel.textContent || '') : '';
        }

        function fechar() {
            dropdown.classList.add('d-none');
            indiceAtivo = -1;
            sincronizarTextoAtual();
        }

        function confirmar(item) {
            select.value = item ? item.value : '';
            select.dispatchEvent(new Event('change', { bubbles: true }));
            fechar();
        }

        function renderLista(termo) {
            var tokens = tokenizar(termo);
            var todas = lerOpcoes();
            visiveis = todas.filter(function (op) {
                for (var i = 0; i < tokens.length; i++) {
                    if (op.norm.indexOf(tokens[i]) === -1) return false;
                }
                return true;
            });

            dropdown.innerHTML = '';
            indiceAtivo = visiveis.length > 0 ? 0 : -1;

            if (visiveis.length === 0) {
                var vazio = document.createElement('div');
                vazio.className = 'list-group-item small text-muted';
                vazio.textContent = 'Nenhum material encontrado.';
                dropdown.appendChild(vazio);
            } else {
                visiveis.slice(0, 40).forEach(function (op, idx) {
                    var btn = document.createElement('button');
                    btn.type = 'button';
                    btn.className =
                        'list-group-item list-group-item-action py-1 px-2 small text-start' +
                        (idx === indiceAtivo ? ' active' : '');
                    btn.textContent = op.label;
                    btn.addEventListener('mousedown', function (ev) {
                        ev.preventDefault();
                        confirmar(op);
                    });
                    dropdown.appendChild(btn);
                });
            }
            dropdown.classList.remove('d-none');
        }

        function destacarIndice() {
            var botoes = dropdown.querySelectorAll('button');
            botoes.forEach(function (b, i) {
                b.classList.toggle('active', i === indiceAtivo);
            });
            if (botoes[indiceAtivo]) {
                botoes[indiceAtivo].scrollIntoView({ block: 'nearest' });
            }
        }

        function onFocus() {
            input.select();
            renderLista('');
        }
        function onInput() {
            renderLista(input.value);
        }
        function onKeyDown(ev) {
            if (ev.key === 'Escape') {
                ev.preventDefault();
                fechar();
                return;
            }
            if (dropdown.classList.contains('d-none')) {
                if (ev.key === 'ArrowDown') {
                    renderLista(input.value);
                }
                return;
            }
            if (ev.key === 'ArrowDown') {
                ev.preventDefault();
                if (visiveis.length > 0) {
                    indiceAtivo = (indiceAtivo + 1) % Math.min(visiveis.length, 40);
                    destacarIndice();
                }
            } else if (ev.key === 'ArrowUp') {
                ev.preventDefault();
                if (visiveis.length > 0) {
                    var maxLen = Math.min(visiveis.length, 40);
                    indiceAtivo = (indiceAtivo - 1 + maxLen) % maxLen;
                    destacarIndice();
                }
            } else if (ev.key === 'Enter') {
                ev.preventDefault();
                if (indiceAtivo >= 0 && visiveis[indiceAtivo]) {
                    confirmar(visiveis[indiceAtivo]);
                }
            }
        }
        function onBlur() {
            window.setTimeout(function () {
                if (!wrapper.contains(document.activeElement)) {
                    fechar();
                }
            }, 120);
        }
        function onLimpar() {
            confirmar(null);
            input.focus();
        }

        input.addEventListener('focus', onFocus);
        input.addEventListener('input', onInput);
        input.addEventListener('keydown', onKeyDown);
        input.addEventListener('blur', onBlur);
        btnLimpar.addEventListener('click', onLimpar);
        sincronizarTextoAtual();

        return function cleanup() {
            input.removeEventListener('focus', onFocus);
            input.removeEventListener('input', onInput);
            input.removeEventListener('keydown', onKeyDown);
            input.removeEventListener('blur', onBlur);
            btnLimpar.removeEventListener('click', onLimpar);
        };
    }

    function initSeletoresMaterialSelect(container) {
        var root = container || document;
        var cleanups = [];
        root.querySelectorAll('select[data-seletor-material-select]').forEach(function (sel) {
            var fn = inicializarSelect(sel);
            if (fn) cleanups.push(fn);
        });
        return function cleanupAll() {
            cleanups.forEach(function (fn) {
                fn();
            });
        };
    }

    window.initSeletoresMaterialSelect = initSeletoresMaterialSelect;

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () {
            initSeletoresMaterialSelect(document);
        });
    } else {
        initSeletoresMaterialSelect(document);
    }
})();

(function () {
    const rootEl = document.getElementById('uploadLoteApp');
    if (!rootEl) return;

    const configChoicesEl = document.getElementById('upload-lote-choices-json');
    const extensoesEl = document.getElementById('extensoes-editaveis-json');

    const parsedChoices = configChoicesEl ? JSON.parse(configChoicesEl.textContent || '{}') : {};
    const statusChoices = parsedChoices.statusChoices || [];
    const responsaveisChoices = parsedChoices.responsaveisChoices || [];
    const revisaoChoices = parsedChoices.revisaoChoices || [];
    const finalidadeChoices = parsedChoices.finalidadeChoices || [];
    const revisoesValidas = new Set(revisaoChoices.map(r => r.value));
    const extensoesEditaveis = extensoesEl ? JSON.parse(extensoesEl.textContent || '{}') : {};
    const csrfToken = rootEl.dataset.csrfToken || '';
    const detalheOsUrl = rootEl.dataset.detalheUrl || '';

    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const previewContainer = document.getElementById('previewContainer');
    const actionContainer = document.getElementById('actionContainer');

    let documentosAgrupados = {};
    let semCodigoContador = 0;
    let adendoSeq = 0;
    let pdfSeq = 0;

    dropzone.addEventListener('click', () => fileInput.click());
    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        processarArquivos(e.dataTransfer.files);
    });
    fileInput.addEventListener('change', (e) => {
        processarArquivos(e.target.files);
        fileInput.value = '';
    });

    function extrairTipoDocumento(codigo) {
        if (!codigo) return '';
        const up = codigo.toUpperCase();
        if (up.startsWith('PO.PRO.')) return 'PO.PRO';
        if (up.startsWith('IT.PRO.')) return 'IT.PRO';
        return up.split('.')[0] || '';
    }

    function obterStem(nomeArquivo) {
        const idx = nomeArquivo.lastIndexOf('.');
        return idx > 0 ? nomeArquivo.slice(0, idx) : nomeArquivo;
    }

    function obterExt(nomeArquivo) {
        const idx = nomeArquivo.lastIndexOf('.');
        return idx > 0 ? nomeArquivo.slice(idx).toLowerCase() : '';
    }

    function decomporNomeArquivo(nomeArquivo) {
        const stem = obterStem(nomeArquivo).trim();
        const m = stem.match(/^((?:PO\.PRO|IT\.PRO|[A-Z]+)\.[A-Z0-9]+\.\d+\.\d+(?:\.\d+)?)(?:\s*(?:[-_]\s*R(\d{1,2})|=R?(\d{1,2})|-(\d{1,2}))(?=$|[\s_\-]))?/i);
        if (m) {
            const codigo = m[1].toUpperCase();
            const dig = m[2] ?? m[3] ?? m[4];
            const revisao = (dig !== undefined && dig !== null && dig !== '')
                ? ('R' + String(parseInt(dig, 10)).padStart(2, '0'))
                : null;
            return { codigo, revisao, comecaComCodigo: true };
        }
        const mCod = nomeArquivo.match(/(?:PO\.PRO|IT\.PRO|[A-Z]+)\.[A-Z0-9]+\.\d+\.\d+(?:\.\d+)?/i);
        const mRev = stem.match(/(?:[-_\s]R(\d{1,2})|=R?(\d{1,2})|-(\d{1,2}))$/i);
        const dig2 = mRev ? (mRev[1] ?? mRev[2] ?? mRev[3]) : null;
        return {
            codigo: mCod ? mCod[0].toUpperCase() : null,
            revisao: dig2 !== null ? ('R' + String(parseInt(dig2, 10)).padStart(2, '0')) : null,
            comecaComCodigo: false
        };
    }

    function numeroRevisao(rev) {
        if (!rev) return -1;
        const m = String(rev).match(/(\d+)/);
        return m ? parseInt(m[1], 10) : -1;
    }

    function organizarPdfsPorRevisao(entry) {
        if (!entry.pdfs || entry.pdfs.length === 0) {
            entry.pdf = null;
            entry.pdfsAnteriores = [];
            return;
        }
        entry.pdfs.sort((a, b) => numeroRevisao(a.revisao) - numeroRevisao(b.revisao));
        const principal = entry.pdfs[entry.pdfs.length - 1];
        entry.pdf = principal.file;
        entry.pdfPrincipalKey = principal.key;
        entry.pdfsAnteriores = entry.pdfs.slice(0, -1);

        if (principal.revisao) {
            if (revisoesValidas.has(principal.revisao)) {
                entry.revisaoDetectada = principal.revisao;
                entry.revisaoSel = principal.revisao;
                entry.revisaoInvalida = null;
            } else {
                entry.revisaoInvalida = principal.revisao;
                if (!entry.revisaoSel) {
                    entry.revisaoSel = 'R09';
                }
            }
        }
    }

    function contarAdendos() {
        let total = 0;
        let semFinalidade = 0;
        for (const doc of Object.values(documentosAgrupados)) {
            if (!doc.codigo) continue;
            doc.adicionais.forEach(ad => {
                total += 1;
                if (!ad.finalidade) semFinalidade += 1;
            });
        }
        return { total, semFinalidade };
    }

    function capturarEstadoAtualFormulario() {
        for (const doc of Object.values(documentosAgrupados)) {
            const elSt = document.getElementById(`status_${doc.id_html}`);
            const elResp = document.getElementById(`resp_${doc.id_html}`);
            const elRev = document.getElementById(`rev_${doc.id_html}`);
            if (elSt) doc.statusSel = elSt.value;
            if (elResp) doc.respSel = elResp.value;
            if (elRev) doc.revisaoSel = elRev.value;
            doc.adicionais.forEach(ad => {
                const elFin = document.getElementById(`ad_fin_${ad.key}`);
                const elDesc = document.getElementById(`ad_desc_${ad.key}`);
                if (elFin) ad.finalidade = elFin.value;
                if (elDesc) ad.descricao = elDesc.value;
            });
        }
    }

    function abrirModalFinalidadeAdendos(apenasVaziosPadrao = true) {
        capturarEstadoAtualFormulario();
        const { total, semFinalidade } = contarAdendos();
        if (total === 0) return;

        const modalEl = document.getElementById('modalFinalidadeAdendosLote');
        const txtEl = document.getElementById('modalFinalidadeTexto');
        const chkVazios = document.getElementById('modalFinalidadeSomenteVazios');
        const selFin = document.getElementById('modalFinalidadeSelect');
        const inpDesc = document.getElementById('modalFinalidadeDesc');

        if (chkVazios) chkVazios.checked = apenasVaziosPadrao && semFinalidade > 0;
        if (selFin) selFin.value = '';
        if (inpDesc) inpDesc.value = '';
        if (txtEl) {
            txtEl.innerHTML = semFinalidade > 0
                ? `Foram identificados <strong>${semFinalidade} arquivo(s) adicional(is)</strong> sem finalidade definida (total de ${total} adendo(s) na fila). Selecione a finalidade para preencher todos de uma só vez:`
                : `Existem <strong>${total} arquivo(s) adicional(is)</strong> na fila. Escolha a finalidade para atualizar todos de uma só vez:`;
        }

        const instance = bootstrap.Modal.getOrCreateInstance(modalEl);
        instance.show();
    }

    function confirmarFinalidadeAdendosLote() {
        const selFin = document.getElementById('modalFinalidadeSelect');
        const inpDesc = document.getElementById('modalFinalidadeDesc');
        const chkVazios = document.getElementById('modalFinalidadeSomenteVazios');

        const fin = selFin ? selFin.value : '';
        if (!fin) {
            alert('Selecione uma finalidade para aplicar aos adendos.');
            if (selFin) selFin.focus();
            return;
        }
        const desc = inpDesc ? inpDesc.value.trim() : '';
        const somenteVazios = chkVazios ? chkVazios.checked : true;

        for (const doc of Object.values(documentosAgrupados)) {
            if (!doc.codigo) continue;
            doc.adicionais.forEach(ad => {
                if (!somenteVazios || !ad.finalidade) {
                    ad.finalidade = fin;
                    if (desc && (!somenteVazios || !ad.descricao)) {
                        ad.descricao = desc;
                    }
                }
            });
        }

        const modalEl = document.getElementById('modalFinalidadeAdendosLote');
        const instance = bootstrap.Modal.getInstance(modalEl);
        if (instance) instance.hide();

        renderizarTodosCards();
    }

    function processarArquivos(files) {
        capturarEstadoAtualFormulario();
        let adendosAdicionadosNesteEnvio = 0;

        Array.from(files).forEach(file => {
            const parsed = decomporNomeArquivo(file.name);
            const codigoExtraido = parsed.codigo;
            const revisaoExtraida = parsed.revisao;
            const ext = obterExt(file.name);

            if (codigoExtraido) {
                if (!documentosAgrupados[codigoExtraido]) {
                    documentosAgrupados[codigoExtraido] = {
                        codigo: codigoExtraido,
                        tipoDoc: extrairTipoDocumento(codigoExtraido),
                        pdf: null,
                        pdfPrincipalKey: null,
                        pdfs: [],
                        pdfsAnteriores: [],
                        editavel: null,
                        adicionais: [],
                        revisaoDetectada: null,
                        revisaoInvalida: null,
                        revisaoSel: '',
                        statusSel: '',
                        respSel: '',
                        id_html: codigoExtraido.replace(/[^A-Z0-9]/gi, '_')
                    };
                }
                const entry = documentosAgrupados[codigoExtraido];
                const permitidasEdit = extensoesEditaveis[entry.tipoDoc] || [];

                const ehPadraoPdf = ext === '.pdf' && parsed.comecaComCodigo;
                const ehPadraoEditavel = entry.tipoDoc !== 'DT' && permitidasEdit.includes(ext) && parsed.comecaComCodigo;

                if (ehPadraoPdf) {
                    if (revisaoExtraida && !revisoesValidas.has(revisaoExtraida)) {
                        entry.revisaoInvalida = revisaoExtraida;
                        if (!entry.revisaoSel) entry.revisaoSel = 'R09';
                    }
                    pdfSeq += 1;
                    const pdfItem = {
                        key: `pdf_${entry.id_html}_${pdfSeq}`,
                        file: file,
                        revisao: revisaoExtraida || ''
                    };
                    const idxExist = entry.pdfs.findIndex(p => p.revisao === pdfItem.revisao);
                    if (idxExist >= 0) {
                        if (file.name.localeCompare(entry.pdfs[idxExist].file.name, 'pt-BR') >= 0) {
                            entry.pdfs[idxExist] = pdfItem;
                        }
                    } else {
                        entry.pdfs.push(pdfItem);
                    }
                    organizarPdfsPorRevisao(entry);
                } else if (ehPadraoEditavel) {
                    if (!entry.editavel || file.name.localeCompare(entry.editavel.name, 'pt-BR') >= 0) {
                        entry.editavel = file;
                    }
                    if (revisaoExtraida && !entry.revisaoDetectada) {
                        if (revisoesValidas.has(revisaoExtraida)) {
                            entry.revisaoDetectada = revisaoExtraida;
                            entry.revisaoSel = revisaoExtraida;
                        } else {
                            entry.revisaoInvalida = revisaoExtraida;
                            if (!entry.revisaoSel) entry.revisaoSel = 'R09';
                        }
                    }
                } else {
                    adendoSeq += 1;
                    entry.adicionais.push({
                        key: `ad_${entry.id_html}_${adendoSeq}`,
                        file: file,
                        finalidade: '',
                        descricao: ''
                    });
                    adendosAdicionadosNesteEnvio += 1;
                }
            } else {
                semCodigoContador++;
                const fakeCode = "SEM_CODIGO_" + semCodigoContador;
                documentosAgrupados[fakeCode] = {
                    codigo: null,
                    tipoDoc: '',
                    pdf: ext === '.pdf' ? file : null,
                    pdfPrincipalKey: null,
                    pdfs: [],
                    pdfsAnteriores: [],
                    editavel: ext !== '.pdf' ? file : null,
                    adicionais: [],
                    revisaoDetectada: revisaoExtraida,
                    revisaoInvalida: null,
                    revisaoSel: '',
                    statusSel: '',
                    respSel: '',
                    id_html: fakeCode
                };
            }
        });

        renderizarTodosCards();

        const { semFinalidade } = contarAdendos();
        if (adendosAdicionadosNesteEnvio > 10 || (adendosAdicionadosNesteEnvio > 0 && semFinalidade > 10)) {
            abrirModalFinalidadeAdendos(true);
        }
    }

    function removerAdendo(codigo, adKey) {
        capturarEstadoAtualFormulario();
        const entry = documentosAgrupados[codigo];
        if (!entry) return;
        entry.adicionais = entry.adicionais.filter(a => a.key !== adKey);
        if (!entry.pdf && !entry.editavel && entry.adicionais.length === 0) {
            delete documentosAgrupados[codigo];
        }
        renderizarTodosCards();
    }

    function adicionarAdendoManual(codigo, inputEl) {
        capturarEstadoAtualFormulario();
        const entry = documentosAgrupados[codigo];
        if (!entry || !inputEl.files || inputEl.files.length === 0) return;
        const qtdNova = inputEl.files.length;
        Array.from(inputEl.files).forEach(file => {
            adendoSeq += 1;
            entry.adicionais.push({
                key: `ad_${entry.id_html}_${adendoSeq}`,
                file: file,
                finalidade: '',
                descricao: ''
            });
        });
        inputEl.value = '';
        renderizarTodosCards();

        const { semFinalidade } = contarAdendos();
        if (qtdNova > 10 || semFinalidade > 10) {
            abrirModalFinalidadeAdendos(true);
        }
    }

    function limparFila() {
        documentosAgrupados = {};
        renderizarTodosCards();
    }

    function escapeHtml(str) {
        return String(str ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function renderizarTodosCards() {
        previewContainer.innerHTML = '';
        const entries = Object.values(documentosAgrupados);

        entries.forEach(doc => {
            const codigoEsc = escapeHtml(doc.codigo || '');
            let arquivosHtml = '';
            if (doc.pdf) {
                const revFinal = doc.revisaoSel || doc.revisaoDetectada;
                const nomePadraoFinal = (doc.codigo && revFinal) ? `${doc.codigo}-${revFinal}.pdf` : null;
                const seraRenomeado = nomePadraoFinal && doc.pdf.name.toUpperCase() !== nomePadraoFinal.toUpperCase();
                const tagRenomear = seraRenomeado
                    ? ` <span class="badge bg-success bg-opacity-10 text-success border border-success border-opacity-25 ms-1">→ ${escapeHtml(nomePadraoFinal)}</span>`
                    : '';
                const rotuloPdf = (doc.pdfsAnteriores && doc.pdfsAnteriores.length > 0) ? 'PDF Principal' : 'PDF';
                arquivosHtml += `<div class="mb-1"><span class="badge bg-danger">${rotuloPdf}</span> <span class="fw-bold">${escapeHtml(doc.pdf.name)}</span>${tagRenomear}</div>`;
            }
            if (doc.pdfsAnteriores && doc.pdfsAnteriores.length > 0) {
                doc.pdfsAnteriores.forEach(pa => {
                    const destinoObs = pa.revisao ? `OBSOLETO/${doc.codigo}-${pa.revisao}_....pdf` : 'OBSOLETO/';
                    arquivosHtml += `
                        <div class="mb-1 small">
                            <span class="badge bg-warning text-dark">Rev. anterior → OBSOLETO</span>
                            <span class="text-muted fw-semibold ms-1">${escapeHtml(pa.file.name)}</span>
                            <span class="badge bg-light text-secondary border ms-1">→ ${escapeHtml(destinoObs)}</span>
                        </div>
                    `;
                });
            }
            if (doc.editavel) {
                const extEdit = obterExt(doc.editavel.name);
                const nomeEditPadrao = doc.codigo ? `${doc.codigo}${extEdit}` : null;
                const renomearEdit = nomeEditPadrao && doc.editavel.name.toUpperCase() !== nomeEditPadrao.toUpperCase();
                const tagRenEdit = renomearEdit
                    ? ` <span class="badge bg-success bg-opacity-10 text-success border border-success border-opacity-25 ms-1">→ ${escapeHtml(nomeEditPadrao)}</span>`
                    : '';
                arquivosHtml += `<div class="mb-1"><span class="badge bg-primary">Editável</span> <span class="fw-bold">${escapeHtml(doc.editavel.name)}</span>${tagRenEdit}</div>`;
            }

            let selectRev = `<select class="form-select form-select-sm" id="rev_${doc.id_html}"><option value="">Manter atual...</option>`;
            revisaoChoices.forEach(r => {
                const sel = doc.revisaoSel === r.value ? 'selected' : '';
                selectRev += `<option value="${r.value}" ${sel}>${r.label}</option>`;
            });
            selectRev += `</select>`;

            let selectStatus = `<select class="form-select form-select-sm" id="status_${doc.id_html}"><option value="">Manter atual...</option>`;
            statusChoices.forEach(s => {
                const sel = doc.statusSel === s.value ? 'selected' : '';
                selectStatus += `<option value="${s.value}" ${sel}>${s.label}</option>`;
            });
            selectStatus += `</select>`;

            let selectResp = `<select class="form-select form-select-sm" id="resp_${doc.id_html}"><option value="">Manter atual...</option>`;
            responsaveisChoices.forEach(r => {
                const sel = doc.respSel === r.value ? 'selected' : '';
                selectResp += `<option value="${r.value}" ${sel}>${r.label}</option>`;
            });
            selectResp += `</select>`;

            const hasError = !doc.codigo;
            const cardClass = hasError ? 'error' : 'success';

            let badgesMeta = doc.codigo
                ? `Código: <strong>${codigoEsc}</strong>`
                : `<span class="text-danger fw-bold">Nenhum código identificado (será ignorado)</span>`;

            if (doc.revisaoDetectada) {
                badgesMeta += ` <span class="badge bg-info text-dark ms-2">Revisão principal: ${escapeHtml(doc.revisaoDetectada)}</span>`;
            }
            if (doc.pdfsAnteriores && doc.pdfsAnteriores.length > 0) {
                const revsAnt = doc.pdfsAnteriores.map(p => p.revisao || '?').join(', ');
                badgesMeta += ` <span class="badge bg-warning text-dark ms-1">+${doc.pdfsAnteriores.length} rev. anterior (${escapeHtml(revsAnt)}) p/ OBSOLETO</span>`;
            }
            if (doc.revisaoInvalida) {
                badgesMeta += ` <span class="badge bg-warning text-dark ms-2">Rev. no arquivo: ${escapeHtml(doc.revisaoInvalida)} (acima de R09 → ajustada para ${escapeHtml(doc.revisaoSel || 'R09')})</span>`;
            }

            let adicionaisHtml = '';
            if (doc.adicionais.length > 0) {
                const itensAd = doc.adicionais.map(ad => {
                    let finOpts = '<option value="">Finalidade obrigatória *</option>';
                    finalidadeChoices.forEach(f => {
                        const sel = ad.finalidade === f.value ? 'selected' : '';
                        finOpts += `<option value="${escapeHtml(f.value)}" ${sel}>${escapeHtml(f.label)}</option>`;
                    });
                    return `
                        <div class="adendo-item mt-2">
                            <div class="row g-2 align-items-center">
                                <div class="col-md-4">
                                    <span class="badge bg-secondary me-1">Adendo</span>
                                    <span class="small fw-semibold">${escapeHtml(ad.file.name)}</span>
                                </div>
                                <div class="col-md-4">
                                    <select class="form-select form-select-sm" id="ad_fin_${escapeHtml(ad.key)}">
                                        ${finOpts}
                                    </select>
                                </div>
                                <div class="col-md-3">
                                    <input type="text" class="form-control form-control-sm" id="ad_desc_${escapeHtml(ad.key)}" value="${escapeHtml(ad.descricao || '')}" placeholder="Observação (opcional)">
                                </div>
                                <div class="col-md-1 text-end">
                                    <button type="button" class="btn btn-sm btn-outline-danger" onclick="removerAdendo('${codigoEsc}', '${escapeHtml(ad.key)}')" title="Remover adendo">×</button>
                                </div>
                            </div>
                        </div>
                    `;
                }).join('');
                adicionaisHtml = `<div class="mt-2 pt-2 border-top"><div class="small fw-bold text-secondary">Arquivos Adicionais / Adendos (${doc.adicionais.length}):</div>${itensAd}</div>`;
            }

            const btnAddAdendoCard = doc.codigo ? `
                <div class="mt-2">
                    <label class="btn btn-sm btn-outline-secondary fw-semibold mb-0" style="cursor: pointer;">
                        + Anexar Adendo a ${codigoEsc}
                        <input type="file" multiple style="display: none;" onchange="adicionarAdendoManual('${codigoEsc}', this)">
                    </label>
                </div>
            ` : '';

            previewContainer.insertAdjacentHTML('beforeend', `
                <div class="file-card ${cardClass}">
                    <div class="row g-3 align-items-end">
                        <div class="col-lg-5">
                            ${arquivosHtml || '<div class="small text-muted fst-italic">Apenas arquivo(s) adicional(is)</div>'}
                            <div class="small text-muted mt-2 pt-2 border-top">${badgesMeta}</div>
                        </div>
                        <div class="col-lg-2 col-md-4">
                            <label class="form-label small mb-1 fw-semibold">Revisão</label>
                            ${selectRev}
                        </div>
                        <div class="col-lg-2 col-md-4">
                            <label class="form-label small mb-1 fw-semibold">Etapa / Status</label>
                            ${selectStatus}
                        </div>
                        <div class="col-lg-3 col-md-4">
                            <label class="form-label small mb-1 fw-semibold">Responsável</label>
                            ${selectResp}
                        </div>
                    </div>
                    ${adicionaisHtml}
                    ${btnAddAdendoCard}
                </div>
            `);
        });

        const { total: totalAdendos } = contarAdendos();
        const btnModalFin = document.getElementById('btnAbrirModalFinalidadeLote');
        const badgeAdendos = document.getElementById('badgeQtdAdendosLote');
        if (btnModalFin && badgeAdendos) {
            badgeAdendos.textContent = String(totalAdendos);
            btnModalFin.style.display = totalAdendos > 0 ? 'inline-block' : 'none';
        }

        if (entries.length > 0) {
            actionContainer.style.setProperty('display', 'flex', 'important');
            document.getElementById('bulkActionsContainer').style.display = 'block';
        } else {
            actionContainer.style.setProperty('display', 'none', 'important');
            document.getElementById('bulkActionsContainer').style.display = 'none';
        }
    }

    function aplicarATodos() {
        const statusGeral = document.getElementById('bulkStatus').value;
        const respGeral = document.getElementById('bulkResp').value;
        for (const doc of Object.values(documentosAgrupados)) {
            if (statusGeral !== "") {
                doc.statusSel = statusGeral;
                const el = document.getElementById(`status_${doc.id_html}`);
                if (el) el.value = statusGeral;
            }
            if (respGeral !== "") {
                doc.respSel = respGeral;
                const el = document.getElementById(`resp_${doc.id_html}`);
                if (el) el.value = respGeral;
            }
        }
    }

    async function salvarTudo() {
        capturarEstadoAtualFormulario();

        const docsValidos = [];
        for (const doc of Object.values(documentosAgrupados)) {
            if (!doc.codigo) continue;
            if (doc.revisaoInvalida && !doc.revisaoSel) {
                alert(`O documento ${doc.codigo} possui revisão ${doc.revisaoInvalida}, acima do limite R09. Ajuste o arquivo ou selecione uma revisão válida.`);
                return;
            }
            for (const ad of doc.adicionais) {
                if (!ad.finalidade) {
                    const elFin = document.getElementById(`ad_fin_${ad.key}`);
                    if (elFin) {
                        elFin.classList.add('is-invalid');
                        elFin.focus();
                    }
                    alert(`É obrigatório selecionar a finalidade para o arquivo adicional "${ad.file.name}" (${doc.codigo}).`);
                    return;
                }
            }
            docsValidos.push(doc);
        }

        if (docsValidos.length === 0) {
            alert('Nenhum arquivo com código válido foi identificado.');
            return;
        }

        const btn = document.getElementById('btnSalvarTudo');
        btn.disabled = true;

        const TAMANHO_PACOTE = 25;
        const totalPacotes = Math.ceil(docsValidos.length / TAMANHO_PACOTE);
        let totalSucessos = 0;
        const todosErros = [];

        try {
            for (let idx = 0; idx < totalPacotes; idx++) {
                const inicio = idx * TAMANHO_PACOTE;
                const pacote = docsValidos.slice(inicio, inicio + TAMANHO_PACOTE);
                btn.innerText = totalPacotes > 1
                    ? `Salvando lote ${idx + 1}/${totalPacotes} (${Math.min(inicio + pacote.length, docsValidos.length)}/${docsValidos.length})...`
                    : 'Salvando...';

                const formData = new FormData();
                const metadata = [];
                formData.append('csrfmiddlewaretoken', csrfToken);

                for (const doc of pacote) {
                    const pdfName = doc.pdf ? doc.pdf.name : null;
                    const editavelName = doc.editavel ? doc.editavel.name : null;
                    const pdfKey = doc.pdf ? `pdf_${doc.id_html}` : null;
                    const editavelKey = doc.editavel ? `edit_${doc.id_html}` : null;
                    const pdfsAnterioresMeta = (doc.pdfsAnteriores || []).map(pa => {
                        formData.append(pa.key, pa.file);
                        return {
                            file_key: pa.key,
                            file_name: pa.file.name,
                            revisao: pa.revisao || ''
                        };
                    });
                    const adicionaisMeta = doc.adicionais.map(ad => {
                        formData.append(ad.key, ad.file);
                        return {
                            file_key: ad.key,
                            file_name: ad.file.name,
                            finalidade: ad.finalidade,
                            descricao: ad.descricao || ''
                        };
                    });

                    metadata.push({
                        codigo: doc.codigo,
                        revisao: doc.revisaoSel || '',
                        status: doc.statusSel || '',
                        responsavel: doc.respSel || '',
                        pdf_key: pdfKey,
                        pdf_file: pdfName,
                        pdfs_anteriores: pdfsAnterioresMeta,
                        editavel_key: editavelKey,
                        editavel_file: editavelName,
                        adicionais: adicionaisMeta
                    });

                    if (doc.pdf && pdfKey) formData.append(pdfKey, doc.pdf);
                    if (doc.editavel && editavelKey) formData.append(editavelKey, doc.editavel);
                }

                formData.append('metadata', JSON.stringify(metadata));

                const res = await fetch(window.location.href, {
                    method: 'POST',
                    body: formData,
                    headers: { 'X-CSRFToken': csrfToken }
                });

                let data = null;
                const contentType = res.headers.get('content-type') || '';
                if (contentType.includes('application/json')) {
                    data = await res.json();
                } else {
                    const texto = await res.text();
                    throw new Error(`Resposta inesperada do servidor (HTTP ${res.status}). ${texto.slice(0, 180)}`);
                }

                if (!res.ok || !data.success) {
                    throw new Error(data.error || `Erro HTTP ${res.status} ao salvar o lote ${idx + 1}.`);
                }

                totalSucessos += (data.sucessos || 0);
                if (data.erros && data.erros.length > 0) {
                    todosErros.push(...data.erros);
                }
            }

            let msg = `${totalSucessos} documento(s) atualizado(s) com sucesso!`;
            if (todosErros.length > 0) {
                msg += `\n\nAvisos / Erros (${todosErros.length}):\n` + todosErros.join('\n');
            }
            alert(msg);
            window.location.href = detalheOsUrl;
        } catch (err) {
            alert('Erro ao salvar: ' + (err && err.message ? err.message : 'Erro na comunicação com o servidor.'));
            btn.innerText = 'Salvar Documentos';
            btn.disabled = false;
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        const bulkStatus = document.getElementById('bulkStatus');
        const bulkResp = document.getElementById('bulkResp');
        const modalFinSel = document.getElementById('modalFinalidadeSelect');
        statusChoices.forEach(s => bulkStatus.insertAdjacentHTML('beforeend', `<option value="${escapeHtml(s.value)}">${escapeHtml(s.label)}</option>`));
        responsaveisChoices.forEach(r => bulkResp.insertAdjacentHTML('beforeend', `<option value="${escapeHtml(r.value)}">${escapeHtml(r.label)}</option>`));
        finalidadeChoices.forEach(f => modalFinSel.insertAdjacentHTML('beforeend', `<option value="${escapeHtml(f.value)}">${escapeHtml(f.label)}</option>`));
    });

    window.abrirModalFinalidadeAdendos = abrirModalFinalidadeAdendos;
    window.confirmarFinalidadeAdendosLote = confirmarFinalidadeAdendosLote;
    window.removerAdendo = removerAdendo;
    window.adicionarAdendoManual = adicionarAdendoManual;
    window.limparFila = limparFila;
    window.aplicarATodos = aplicarATodos;
    window.salvarTudo = salvarTudo;
})();

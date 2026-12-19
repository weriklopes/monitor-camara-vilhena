// =========================================
// NAVEGAÇÃO ENTRE ABAS
// =========================================
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        const alvo = document.getElementById(btn.dataset.tab);
        if (alvo) alvo.classList.add('active');
    });
});

// =========================================
// ABA 1: VEREADORES E MODAL
// =========================================
let todosVereadores = [];

function renderizarVereadores() {
    const container = document.getElementById('lista-vereadores');
    if (!container) return;

    const termo = (document.getElementById('busca-vereador')?.value || '').toLowerCase();
    const filtrados = todosVereadores.filter(v =>
        `${v.nome} ${v.partido}`.toLowerCase().includes(termo)
    );

    if (filtrados.length === 0) {
        container.innerHTML = `<div class="estado-vazio" style="grid-column: 1 / -1;">Nenhum vereador encontrado.</div>`;
        return;
    }

    container.innerHTML = filtrados.map((v, idx) => `
        <div class="card-vereador">
            <img src="${v.foto || 'https://via.placeholder.com/150?text=Foto'}" alt="${v.nome}">
            <h3>${v.nome}</h3>
            <span class="badge-partido">${v.partido || 'N/I'}</span>
            <div class="stats-card">
                <div><strong>${v.total_projetos ?? 0}</strong>Projetos</div>
                <div><strong>${v.presenca || 'N/D'}</strong>Presença</div>
            </div>
            <button class="btn-perfil" onclick="abrirModal(${idx})">Ver Projetos e Detalhes</button>
        </div>
    `).join('');
}

function abrirModal(index) {
    const v = todosVereadores[index];
    if (!v) return;

    const modal = document.getElementById('modal-vereador');
    const conteudo = document.getElementById('conteudo-modal');
    const projetos = Array.isArray(v.ultimos_projetos) ? v.ultimos_projetos : [];

    conteudo.innerHTML = `
        <div style="display:flex; align-items:center; gap:16px; margin-bottom:18px;">
            <img src="${v.foto || 'https://via.placeholder.com/150?text=Foto'}" alt="${v.nome}" style="width:76px; height:76px; border-radius:50%; object-fit:cover; border:3px solid #0284c7;">
            <div>
                <h2 style="color:#0f172a; margin-bottom:4px;">${v.nome}</h2>
                <span class="badge-partido">${v.partido || 'N/I'}</span>
            </div>
        </div>
        <div class="stats-card" style="margin-bottom:18px;">
            <div><strong>${v.total_projetos ?? 0}</strong>Projetos e matérias</div>
            <div><strong>${v.presenca || 'N/D'}</strong>Presença em ${new Date().getFullYear()}</div>
        </div>
        <h3 style="margin-bottom:10px; color:#0f172a;">Últimos Projetos Apresentados</h3>
        ${projetos.length > 0
            ? projetos.map(p => `
                <div class="projeto-item">
                    <strong>${p.titulo || p.tipo || 'Projeto'}</strong>
                    <p style="font-size:0.88rem; color:#475569; margin:4px 0;">${p.ementa || ''}</p>
                    ${p.link ? `<a href="${p.link}" target="_blank" rel="noopener noreferrer">Ver no SAPL ↗</a>` : ''}
                </div>
            `).join('')
            : `<div class="estado-vazio">Nenhum projeto recente encontrado. Rode <code>python coletor/scraper.py</code> para atualizar.</div>`
        }
        <a href="${v.link_sapl || 'https://sapl.vilhena.ro.leg.br/'}" target="_blank" rel="noopener noreferrer" class="btn-perfil" style="margin-top:14px;">Ver Perfil Completo no SAPL ↗</a>
    `;
    modal.classList.add('ativo');
}

document.getElementById('fechar-modal')?.addEventListener('click', () => {
    document.getElementById('modal-vereador')?.classList.remove('ativo');
});

document.getElementById('modal-vereador')?.addEventListener('click', (e) => {
    if (e.target.id === 'modal-vereador') e.target.classList.remove('ativo');
});

async function carregarVereadores() {
    try {
        const resp = await fetch('./dados/vereadores.json');
        if (!resp.ok) throw new Error('Arquivo não encontrado');
        const dados = await resp.json();
        todosVereadores = Array.isArray(dados) ? dados : (dados.vereadores || []);
        renderizarVereadores();
    } catch (erro) {
        const container = document.getElementById('lista-vereadores');
        if (container) {
            container.innerHTML = `<div class="estado-vazio" style="grid-column:1/-1;">Não foi possível carregar <code>dados/vereadores.json</code>. Abra pelo Live Server.</div>`;
        }
    }
}

document.getElementById('busca-vereador')?.addEventListener('input', renderizarVereadores);
carregarVereadores();

// =========================================
// ABA 2: PROCESSOS JUDICIAIS
// =========================================
async function carregarProcessos() {
    const container = document.getElementById('lista-processos');
    const badgeData = document.getElementById('atualizacao-processos');
    if (!container) return;

    try {
        const resp = await fetch('./dados/processos.json');
        if (!resp.ok) throw new Error('Arquivo não encontrado');
        const dados = await resp.json();

        if (badgeData && dados.ultima_atualizacao) {
            badgeData.textContent = `Atualizado em: ${dados.ultima_atualizacao}`;
        }

        const lista = Array.isArray(dados.processos) ? dados.processos : [];
        if (lista.length === 0) {
            container.innerHTML = `<div class="estado-vazio">Nenhum processo cadastrado. Consulte os portais oficiais acima.</div>`;
            return;
        }

        container.innerHTML = lista.map(p => `
            <div class="projeto-item">
                <strong>${p.numero || 'Processo'} — ${p.vereador || ''}</strong>
                <p style="font-size:0.9rem; color:#475569; margin:4px 0;">${p.descricao || ''}</p>
                ${p.link ? `<a href="${p.link}" target="_blank" rel="noopener noreferrer">Consultar no Tribunal ↗</a>` : ''}
            </div>
        `).join('');
    } catch (erro) {
        container.innerHTML = `<div class="estado-vazio">Nenhum registro carregado ainda.</div>`;
    }
}

carregarProcessos();

// =========================================
// ABA 3: GASTOS E SALÁRIOS (DIÁRIAS + FOLHA)
// =========================================
let todosGastos = [];

function formatarMoeda(valor) {
    return Number(valor || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
}

function renderizarResumoGastos(lista) {
    const totalDiarias = lista.reduce((soma, g) => soma + Number(g.diarias_ano || 0), 0);
    const totalGabinete = lista.reduce((soma, g) => soma + Number(g.gastos_gabinete || 0), 0);
    const container = document.getElementById('resumo-gastos');
    if (!container) return;

    container.innerHTML = `
        <div class="kpi-card">
            <strong>${lista.length}</strong>
            <span>Vereadores/beneficiários com dados</span>
        </div>
        <div class="kpi-card">
            <strong>${formatarMoeda(totalDiarias)}</strong>
            <span>Total em diárias no ano</span>
        </div>
        <div class="kpi-card">
            <strong>${formatarMoeda(totalGabinete)}</strong>
            <span>Total de gastos de gabinete</span>
        </div>
    `;
}

function renderizarGastos() {
    const container = document.getElementById('lista-gastos');
    if (!container) return;
    const termo = (document.getElementById('busca-gasto')?.value || '').toLowerCase();

    if (todosGastos.length === 0) {
        container.innerHTML = `
            <div class="estado-vazio" style="grid-column: 1 / -1;">
                <strong>Nenhum registro financeiro cadastrado até o momento.</strong><br>
                Rode <code>python coletor/importar_csv.py</code> para atualizar automaticamente.
            </div>
        `;
        return;
    }

    const filtrados = todosGastos.filter(g =>
        `${g.vereador || ''} ${g.cargo || ''} ${g.lotacao || ''}`.toLowerCase().includes(termo)
    );

    if (filtrados.length === 0) {
        container.innerHTML = `<div class="estado-vazio" style="grid-column: 1 / -1;">Nenhum nome ou função encontrada para essa busca.</div>`;
        return;
    }

    container.innerHTML = filtrados.map(g => {
        const totalGeral = Number(g.salario_bruto || 0) + Number(g.diarias_ano || 0) + Number(g.gastos_gabinete || 0);
        const listaDiarias = Array.isArray(g.detalhes_diarias) ? g.detalhes_diarias : [];

        const htmlDiarias = listaDiarias.length > 0
            ? `
                <details class="detalhes-diarias">
                    <summary>Ver ${listaDiarias.length} viagem(ns) / diária(s) do CSV</summary>
                    <div class="lista-viagens">
                        ${listaDiarias.map(d => `
                            <div class="item-viagem">
                                <strong>${d.destino || 'Destino não informado'}</strong> (${d.data_saida || '?'} a ${d.data_retorno || '?'})<br>
                                <span>Qtd: ${d.quantidade || 0} • Unit.: ${formatarMoeda(d.valor_unitario)} • Total: <strong>${formatarMoeda(d.valor_total)}</strong></span>
                                ${d.devolucao > 0 ? `<br><span style="color:#b45309;">Devolução: ${formatarMoeda(d.devolucao)}</span>` : ''}
                            </div>
                        `).join('')}
                    </div>
                </details>
            `
            : '';

        return `
            <div class="card-gasto">
                <h4>${g.vereador || 'Parlamentar'}</h4>
                <span class="badge-cargo">${g.cargo || 'Função não informada'}</span>
                ${g.lotacao ? `<span class="ref-mes">Lotação: ${g.lotacao}</span>` : ''}
                ${g.matricula ? `<span class="ref-mes">Matrícula: ${g.matricula}${g.situacao ? ` • ${g.situacao}` : ''}</span>` : ''}
                <span class="ref-mes">Referência: ${g.mes_referencia || 'N/I'}</span>

                <div class="linha-valor"><span>Remuneração (Bruto):</span> <strong>${formatarMoeda(g.salario_bruto)}</strong></div>
                <div class="linha-valor"><span>Diárias no ano (${g.qtd_diarias || 0}):</span> <strong>${formatarMoeda(g.diarias_ano)}</strong></div>
                <div class="linha-valor"><span>Gastos de gabinete:</span> <strong>${formatarMoeda(g.gastos_gabinete)}</strong></div>
                <div class="linha-valor total-item"><span>Total registrado (Bruto + Diárias):</span> <strong>${formatarMoeda(totalGeral)}</strong></div>

                ${htmlDiarias}

                <a href="${g.link_oficial || 'https://vilhena.ro.leg.br/'}" target="_blank" rel="noopener noreferrer" class="btn-perfil" style="margin-top:12px;">Ver na Transparência ↗</a>
            </div>
        `;
    }).join('');
}

async function carregarGastos() {
    const badgeData = document.getElementById('atualizacao-gastos');
    const badgeRanking = document.getElementById('atualizacao-ranking');
    try {
        const resp = await fetch('./dados/gastos.json');
        if (!resp.ok) throw new Error('Arquivo não encontrado');
        const dados = await resp.json();

        if (dados.ultima_atualizacao) {
            if (badgeData) badgeData.textContent = `Atualizado em: ${dados.ultima_atualizacao}`;
            if (badgeRanking) badgeRanking.textContent = `Atualizado em: ${dados.ultima_atualizacao}`;
        }

        todosGastos = Array.isArray(dados.gastos) ? dados.gastos : [];
        renderizarResumoGastos(todosGastos);
        renderizarGastos();
        renderizarRanking3D();
    } catch (erro) {
        todosGastos = [];
        renderizarResumoGastos([]);
        renderizarGastos();
        renderizarRanking3D();
    }
}

document.getElementById('busca-gasto')?.addEventListener('input', renderizarGastos);
carregarGastos();

// =========================================
// ABA 4: RANKING & MAPA 3D
// =========================================
function parseDataBR(str) {
    if (!str) return null;
    const partes = str.trim().split('/');
    if (partes.length === 3) {
        const [d, m, a] = partes.map(Number);
        if (d && m && a) return new Date(a, m - 1, d);
    }
    const iso = new Date(str);
    return isNaN(iso.getTime()) ? null : iso;
}

function somarDiariasNoPeriodo(item, dias) {
    if (dias >= 365) return Number(item.diarias_ano || 0);
    const detalhes = Array.isArray(item.detalhes_diarias) ? item.detalhes_diarias : [];
    if (detalhes.length === 0) return 0;

    const limite = new Date();
    limite.setDate(limite.getDate() - dias);

    return detalhes.reduce((soma, d) => {
        const dt = parseDataBR(d.data_saida || d.data_retorno);
        if (dt && dt >= limite) {
            return soma + Number(d.valor_total || 0);
        }
        return soma;
    }, 0);
}

function renderizarRanking3D() {
    const container3d = document.getElementById('barras-3d');
    const containerLista = document.getElementById('tabela-ranking');
    const legenda = document.getElementById('legenda-3d');
    if (!container3d || !containerLista) return;

    const dias = Number(document.getElementById('filtro-periodo')?.value || 365);
    const metrica = document.getElementById('filtro-metrica')?.value || 'diarias';

    if (todosGastos.length === 0) {
        container3d.innerHTML = '';
        containerLista.innerHTML = `<div class="estado-vazio">Rode <code>python coletor/importar_csv.py</code> para gerar o ranking.</div>`;
        return;
    }

    const ranking = todosGastos.map(g => {
        const diariasPeriodo = somarDiariasNoPeriodo(g, dias);
        const gabinete = Number(g.gastos_gabinete || 0);
        const salario = Number(g.salario_bruto || 0);
        let valor = diariasPeriodo;
        if (metrica === 'extras') valor = diariasPeriodo + gabinete;
        if (metrica === 'total') valor = diariasPeriodo + gabinete + salario;
        return {
            nome: g.vereador || 'Não informado',
            cargo: g.cargo || '',
            valor
        };
    })
    .filter(x => x.valor > 0)
    .sort((a, b) => b.valor - a.valor);

    if (ranking.length === 0) {
        container3d.innerHTML = '';
        containerLista.innerHTML = `<div class="estado-vazio">Nenhum gasto registrado nos últimos ${dias} dias. Tente mudar o filtro para <strong>Todo o ano</strong>.</div>`;
        return;
    }

    const top8 = ranking.slice(0, 8);
    const maxValor = Math.max(...top8.map(x => x.valor), 1);

    container3d.innerHTML = top8.map((item, idx) => {
        const alturaPx = Math.max(18, Math.round((item.valor / maxValor) * 165));
        const classePodio = idx === 0 ? 'ouro' : idx === 1 ? 'prata' : idx === 2 ? 'bronze' : '';
        const primeiroNome = item.nome.split(' ')[0];

        return `
            <div class="coluna-3d-wrap">
                <div class="valor-topo-3d">${formatarMoeda(item.valor).replace(',00', '')}</div>
                <div class="barra-3d ${classePodio}" style="height:${alturaPx}px"
                     onmouseenter="atualizarLegenda3D('${item.nome.replace(/'/g, '')}', '${formatarMoeda(item.valor)}', ${idx + 1})">
                    <div class="barra-face barra-frente"></div>
                    <div class="barra-face barra-lado"></div>
                    <div class="barra-face barra-topo"></div>
                </div>
                <div class="rotulo-3d" title="${item.nome}">${idx + 1}º ${primeiroNome}</div>
            </div>
        `;
    }).join('');

    if (legenda) {
        legenda.textContent = `1º lugar: ${top8[0].nome} — ${formatarMoeda(top8[0].valor)}`;
    }

    const top15 = ranking.slice(0, 15);
    containerLista.innerHTML = top15.map((item, idx) => {
        const pct = Math.max(3, Math.round((item.valor / maxValor) * 100));
        const classePos = idx === 0 ? 'top1' : idx === 1 ? 'top2' : idx === 2 ? 'top3' : '';
        return `
            <div class="item-ranking">
                <div class="pos-ranking ${classePos}">${idx + 1}º</div>
                <div>
                    <strong>${item.nome}</strong>
                    <span class="subtexto" style="margin-left:6px; font-size:0.8rem;">${item.cargo}</span>
                    <div class="barra-progresso-wrap">
                        <div class="barra-progresso" style="width:${pct}%"></div>
                    </div>
                </div>
                <strong style="color:#0f172a; font-size:1rem;">${formatarMoeda(item.valor)}</strong>
            </div>
        `;
    }).join('');
}

function atualizarLegenda3D(nome, valor, pos) {
    const legenda = document.getElementById('legenda-3d');
    if (legenda) legenda.textContent = `${pos}º lugar: ${nome} — ${valor}`;
}

// Controles interativos de rotação do mapa 3D
const cena3d = document.getElementById('cena-3d');
const palcoWrapper = document.getElementById('palco-3d-wrapper');
const sliderX = document.getElementById('rot-x');
const sliderY = document.getElementById('rot-y');
let arrastando3d = false;
let inicioX = 0;
let inicioY = 0;
let rotX = 22;
let rotY = -24;

function aplicarRotacao3D() {
    if (cena3d) {
        cena3d.style.transform = `rotateX(${rotX}deg) rotateY(${rotY}deg)`;
    }
    if (sliderX) sliderX.value = Math.round(rotX);
    if (sliderY) sliderY.value = Math.round(rotY);
}

sliderX?.addEventListener('input', () => { rotX = Number(sliderX.value); aplicarRotacao3D(); });
sliderY?.addEventListener('input', () => { rotY = Number(sliderY.value); aplicarRotacao3D(); });
document.getElementById('reset-3d')?.addEventListener('click', () => { rotX = 22; rotY = -24; aplicarRotacao3D(); });

palcoWrapper?.addEventListener('mousedown', (e) => {
    arrastando3d = true;
    inicioX = e.clientX;
    inicioY = e.clientY;
});

window.addEventListener('mousemove', (e) => {
    if (!arrastando3d) return;
    const dx = e.clientX - inicioX;
    const dy = e.clientY - inicioY;
    inicioX = e.clientX;
    inicioY = e.clientY;
    rotY = Math.max(-60, Math.min(60, rotY + dx * 0.4));
    rotX = Math.max(5, Math.min(55, rotX - dy * 0.4));
    aplicarRotacao3D();
});

window.addEventListener('mouseup', () => { arrastando3d = false; });

document.getElementById('filtro-periodo')?.addEventListener('change', renderizarRanking3D);
document.getElementById('filtro-metrica')?.addEventListener('change', renderizarRanking3D);

// =========================================
// ABA 5: VOTAÇÕES EM DESTAQUE
// =========================================
let todasVotacoes = [];

function classeVoto(voto) {
    const v = (voto || '').toLowerCase();
    if (v.includes('favor')) return 'a-favor';
    if (v.includes('contra')) return 'contra';
    if (v.includes('absten')) return 'abstencao';
    return 'ausente';
}

function renderizarVotacoes() {
    const container = document.getElementById('lista-votacoes');
    if (!container) return;

    const termo = (document.getElementById('busca-votacao')?.value || '').toLowerCase();

    if (todasVotacoes.length === 0) {
        container.innerHTML = `
            <div class="estado-vazio">
                <strong>Nenhuma votação cadastrada até o momento.</strong><br>
                Rode <code>python coletor/importar_votacoes.py</code> para atualizar.
            </div>
        `;
        return;
    }

    const filtradas = todasVotacoes.filter(v => {
        const texto = `${v.titulo} ${v.resumo} ${v.status} ${(v.votos || []).map(x => x.vereador).join(' ')}`.toLowerCase();
        return texto.includes(termo);
    });

    if (filtradas.length === 0) {
        container.innerHTML = `<div class="estado-vazio">Nenhuma votação encontrada para essa busca.</div>`;
        return;
    }

    container.innerHTML = filtradas.map(v => {
        const votos = Array.isArray(v.votos) ? v.votos : [];
        const favor = votos.filter(x => (x.voto || '').toLowerCase().includes('favor')).length;
        const contra = votos.filter(x => (x.voto || '').toLowerCase().includes('contra')).length;
        const abstencao = votos.filter(x => (x.voto || '').toLowerCase().includes('absten')).length;
        const ausente = votos.filter(x => (x.voto || '').toLowerCase().includes('ausente')).length;

        const statusClasse = (v.status || '').toLowerCase().includes('aprov')
            ? 'aprovado'
            : (v.status || '').toLowerCase().includes('rejeit')
                ? 'rejeitado'
                : '';

        return `
            <div class="card-votacao">
                <div class="votacao-topo">
                    <h4>${v.titulo || 'Votação'}</h4>
                    <span class="badge-status ${statusClasse}">${v.status || 'Registrada'}</span>
                </div>
                <span class="votacao-meta">Data: ${v.data || 'N/I'}</span>
                <p class="votacao-resumo">${v.resumo || ''}</p>

                <div class="placar-votacao">
                    <span class="placar-item placar-favor">✅ A favor: ${favor}</span>
                    <span class="placar-item placar-contra">❌ Contra: ${contra}</span>
                    <span class="placar-item placar-abstencao">⚠️ Abstenção: ${abstencao}</span>
                    <span class="placar-item placar-ausente">⚪ Ausente: ${ausente}</span>
                </div>

                <div class="grid-votos">
                    ${votos.map(x => `
                        <div class="item-voto">
                            <span><strong>${x.vereador}</strong></span>
                            <span class="voto-tag ${classeVoto(x.voto)}">${x.voto}</span>
                        </div>
                    `).join('')}
                </div>

                <a href="${v.link_oficial || 'https://sapl.vilhena.ro.leg.br/'}" target="_blank" rel="noopener noreferrer" class="btn-perfil">Conferir no SAPL ↗</a>
            </div>
        `;
    }).join('');
}

async function carregarVotacoes() {
    const badgeData = document.getElementById('atualizacao-votacoes');
    try {
        const resp = await fetch('./dados/votacoes.json');
        if (!resp.ok) throw new Error('Arquivo não encontrado');
        const dados = await resp.json();

        if (badgeData && dados.ultima_atualizacao) {
            badgeData.textContent = `Atualizado em: ${dados.ultima_atualizacao}`;
        }

        todasVotacoes = Array.isArray(dados.votacoes) ? dados.votacoes : [];
        renderizarVotacoes();
    } catch (erro) {
        todasVotacoes = [];
        renderizarVotacoes();
    }
}

document.getElementById('busca-votacao')?.addEventListener('input', renderizarVotacoes);
carregarVotacoes();

// =========================================
// ABA 6: NOTÍCIAS RECENTES
// =========================================
let todasNoticias = [];

function renderizarNoticias() {
    const container = document.getElementById('lista-noticias');
    if (!container) return;

    const termo = (document.getElementById('busca-noticia')?.value || '').toLowerCase();

    if (todasNoticias.length === 0) {
        container.innerHTML = `
            <div class="estado-vazio" style="grid-column: 1 / -1;">
                <strong>Nenhuma notícia carregada até o momento.</strong><br>
                Rode <code>python coletor/importar_noticias.py</code> para buscar na internet.
            </div>
        `;
        return;
    }

    const filtradas = todasNoticias.filter(item => {
        const textoNoticias = (item.noticias || []).map(n => `${n.titulo} ${n.fonte}`).join(' ');
        return `${item.vereador} ${textoNoticias}`.toLowerCase().includes(termo);
    });

    if (filtradas.length === 0) {
        container.innerHTML = `<div class="estado-vazio" style="grid-column: 1 / -1;">Nenhuma notícia ou vereador encontrado para essa busca.</div>`;
        return;
    }

    container.innerHTML = filtradas.map(item => {
        const lista = Array.isArray(item.noticias) ? item.noticias : [];
        const corpoHtml = lista.length > 0
            ? lista.map(n => `
                <div class="item-noticia">
                    <a href="${n.link}" target="_blank" rel="noopener noreferrer">${n.titulo} ↗</a>
                    <small>${n.fonte || 'Notícia'} • ${n.data || 'Data não informada'}</small>
                </div>
            `).join('')
            : `<p class="subtexto" style="margin:0;">Nenhuma notícia recente encontrada para este vereador.</p>`;

        return `
            <div class="card-noticia-vereador">
                <div class="noticia-cabecalho">
                    <h4>${item.vereador}</h4>
                    <span class="badge-qtd">${lista.length} notícia(s)</span>
                </div>
                ${corpoHtml}
            </div>
        `;
    }).join('');
}

async function carregarNoticias() {
    const badgeData = document.getElementById('atualizacao-noticias');
    try {
        const resp = await fetch('./dados/noticias.json');
        if (!resp.ok) throw new Error('Arquivo não encontrado');
        const dados = await resp.json();

        if (badgeData && dados.ultima_atualizacao) {
            badgeData.textContent = `Atualizado em: ${dados.ultima_atualizacao}`;
        }

        todasNoticias = Array.isArray(dados.por_vereador) ? dados.por_vereador : [];
        renderizarNoticias();
    } catch (erro) {
        todasNoticias = [];
        renderizarNoticias();
    }
}

document.getElementById('busca-noticia')?.addEventListener('input', renderizarNoticias);
carregarNoticias();
// =========================================
// PWA & ALERTAS NO ANDROID
// =========================================
if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
}

async function verificarNovidades() {
    try {
        const resp = await fetch("./dados/noticias.json?t=" + Date.now());
        if (!resp.ok) return;
        const dados = await resp.json();
        const novaData = dados.ultima_atualizacao;
        const ultimaVista = localStorage.getItem("ultima_atualizacao_vista");

        if (novaData && ultimaVista && novaData !== ultimaVista) {
            if ("Notification" in window && Notification.permission === "granted") {
                new Notification("🏛️ Novidade na Câmara de Vilhena!", {
                    body: `Dados atualizados em ${novaData}. Toque para conferir.`,
                    icon: "https://cdn-icons-png.flaticon.com/512/921/921347.png"
                });
            }
        }
        if (novaData) {
            localStorage.setItem("ultima_atualizacao_vista", novaData);
        }
    } catch (e) {}
}

if ("Notification" in window && Notification.permission === "default") {
    document.body.addEventListener("click", () => {
        Notification.requestPermission();
    }, { once: true });
}

verificarNovidades();
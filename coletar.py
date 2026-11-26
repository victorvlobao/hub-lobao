#!/usr/bin/env python3
"""Coleta de dados do Lobão Hub (roda no GitHub Actions antes de publicar).

Gera em data/:
  mercado.json   índices, câmbio, commodities, ações (Yahoo Finance) + Selic, CDI e IPCA (Banco Central)
  ativos.json    FIIs e ações de tickers.txt: preço, variação, proventos e DY 12m
  noticias.json  manchetes dos principais veículos (RSS), classificadas por tema

Só usa a biblioteca padrão do Python. Se uma fonte falhar, as outras seguem.
"""
import json, os, re, sys, time, html, datetime as dt, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

OUT = 'data'
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
      'Accept': '*/*', 'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8'}
AGORA = dt.datetime.now(dt.timezone.utc)


def log(*a):
    print(*a, flush=True)


def baixar(url, timeout=25, tentativas=3):
    erro = None
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            erro = e
            time.sleep(1.5 * (i + 1))
    raise erro


def salvar(nome, obj):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, nome), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    log(f'  -> {nome}: {os.path.getsize(os.path.join(OUT, nome)) // 1024} KB')


# ---------------------------------------------------------------- Yahoo
def yahoo(sym, rng='5y', itv='1d', div=False):
    erro = None
    for host in ('query1', 'query2'):
        u = (f'https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}'
             f'?range={rng}&interval={itv}&includePrePost=false' + ('&events=div' if div else ''))
        try:
            j = json.loads(baixar(u))
            res = j['chart']['result'][0]
            ts = res.get('timestamp') or []
            cl = res['indicators']['quote'][0].get('close') or []
            serie = [(int(t // 86400), c) for t, c in zip(ts, cl) if c is not None]
            if not serie:
                raise ValueError('série vazia')
            # um ponto por dia (o último do dia)
            d = {}
            for k, c in serie:
                d[k] = c
            serie = sorted(d.items())
            return res, serie
        except Exception as e:
            erro = e
    raise erro


def arred(v):
    if v is None:
        return None
    a = abs(v)
    return round(v, 6 if a < 1 else 4 if a < 10 else 2)


def variacoes(serie, preco):
    ant = serie[-2][1] if len(serie) > 1 else serie[-1][1]
    var_dia = (preco / ant - 1) * 100 if ant else 0
    alvo = serie[-1][0] - 365
    base = next((c for k, c in serie if k >= alvo), None)
    var_12m = (preco / base - 1) * 100 if base and serie[0][0] <= alvo + 7 else None
    return round(var_dia, 3), (round(var_12m, 2) if var_12m is not None else None)


MERCADO = [
    ('^BVSP', 'Ibovespa', 'Índices', 'pts'),
    ('^GSPC', 'S&P 500', 'Índices', 'pts'),
    ('^IXIC', 'Nasdaq', 'Índices', 'pts'),
    ('^DJI', 'Dow Jones', 'Índices', 'pts'),
    ('BRL=X', 'Dólar', 'Câmbio', 'BRL'),
    ('EURBRL=X', 'Euro', 'Câmbio', 'BRL'),
    ('^TNX', 'Treasury 10 anos (EUA)', 'Juros', '%'),
    ('BZ=F', 'Petróleo Brent', 'Commodities', 'USD'),
    ('GC=F', 'Ouro', 'Commodities', 'USD'),
    ('BTC-USD', 'Bitcoin', 'Cripto', 'USD'),
    ('ETH-USD', 'Ethereum', 'Cripto', 'USD'),
    ('PETR4.SA', 'Petrobras PN', 'Ações BR', 'BRL'),
    ('VALE3.SA', 'Vale ON', 'Ações BR', 'BRL'),
    ('ITUB4.SA', 'Itaú PN', 'Ações BR', 'BRL'),
    ('BBAS3.SA', 'Banco do Brasil ON', 'Ações BR', 'BRL'),
    ('WEGE3.SA', 'WEG ON', 'Ações BR', 'BRL'),
    ('BOVA11.SA', 'ETF BOVA11', 'ETFs', 'BRL'),
    ('IVVB11.SA', 'ETF IVVB11 (S&P em R$)', 'ETFs', 'BRL'),
    ('XFIX11.SA', 'ETF XFIX11 (FIIs)', 'ETFs', 'BRL'),
]


def bcb(serie):
    u = f'https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados/ultimos/1?formato=json'
    j = json.loads(baixar(u))
    return j[-1]


def coletar_mercado():
    log('Mercado…')
    ativos = []
    for sym, nome, grupo, moeda in MERCADO:
        try:
            res, serie = yahoo(sym)
            preco = res['meta'].get('regularMarketPrice') or serie[-1][1]
            vd, v12 = variacoes(serie, preco)
            ativos.append({'id': sym, 'nome': nome, 'grupo': grupo, 'moeda': moeda, 'ultimo': arred(preco),
                           'var_dia': vd, 'var_12m': v12, 'serie': [[k, arred(c)] for k, c in serie]})
            log(f'  ok {sym}')
        except Exception as e:
            log(f'  falhou {sym}: {e}')
        time.sleep(0.4)
    ind = {}
    for chave, cod in (('selic', 432), ('cdi', 4389), ('ipca12', 13522)):
        try:
            r = bcb(cod)
            ind[chave] = float(r['valor'].replace(',', '.'))
            if chave == 'ipca12':
                ind['ipca_ref'] = r['data'][3:]
            log(f'  ok BCB {chave}={ind[chave]}')
        except Exception as e:
            log(f'  falhou BCB {chave}: {e}')
    return {'atualizado': AGORA.isoformat(), 'indicadores': ind, 'ativos': ativos}


# ---------------------------------------------------------------- FIIs e ações
def ler_tickers():
    fiis, acoes, atual = [], [], None
    for linha in open('tickers.txt', encoding='utf-8'):
        linha = linha.split('#')[0].strip()
        if not linha:
            continue
        if linha.lower().startswith('[fii'):
            atual = fiis
        elif linha.lower().startswith('[a'):
            atual = acoes
        elif atual is not None:
            atual.extend(t.strip().upper() for t in linha.replace(',', ' ').split() if t.strip())
    return [(t, 'FII') for t in fiis] + [(t, 'Ação') for t in acoes]


def coletar_ativos():
    log('FIIs e ações…')
    out = []
    for t, tipo in ler_tickers():
        try:
            res, serie = yahoo(t + '.SA', rng='1y', itv='1d', div=True)
            meta = res['meta']
            preco = meta.get('regularMarketPrice') or serie[-1][1]
            vd, v12 = variacoes(serie, preco)
            divs = (res.get('events') or {}).get('dividends') or {}
            limite = AGORA.timestamp() - 365 * 86400
            dv = sorted(((d['date'], d['amount']) for d in divs.values() if d.get('date', 0) >= limite))
            soma = sum(a for _, a in dv)
            closes = [c for _, c in serie]
            semanal = serie[::5] + ([serie[-1]] if (len(serie) - 1) % 5 else [])
            out.append({'t': t, 'tipo': tipo, 'nome': meta.get('longName') or meta.get('shortName') or t,
                        'preco': arred(preco), 'var_dia': vd, 'var_12m': v12,
                        'min52': arred(min(closes)), 'max52': arred(max(closes)),
                        'div12m': round(soma, 4) if soma else 0, 'dy12m': round(soma / preco * 100, 2) if soma and preco else 0,
                        'ult_div': ({'data': dt.datetime.fromtimestamp(dv[-1][0], dt.timezone.utc).strftime('%Y-%m-%d'),
                                     'valor': round(dv[-1][1], 4)} if dv else None),
                        'serie': [[k, arred(c)] for k, c in semanal]})
            log(f'  ok {t}')
        except Exception as e:
            log(f'  falhou {t}: {e}')
        time.sleep(0.4)
    return {'atualizado': AGORA.isoformat(), 'ativos': out}


# ---------------------------------------------------------------- Notícias
FEEDS = [
    ('InfoMoney', 'https://www.infomoney.com.br/feed/', 'pt'),
    ('Money Times', 'https://www.moneytimes.com.br/feed/', 'pt'),
    ('Exame', 'https://exame.com/feed/', 'pt'),
    ('g1 Economia', 'https://g1.globo.com/rss/g1/economia/', 'pt'),
    ('CNN Brasil', 'https://www.cnnbrasil.com.br/economia/feed/', 'pt'),
    ('Bloomberg Línea', 'https://www.bloomberglinea.com.br/arc/outboundfeeds/rss/?outputType=xml', 'pt'),
    ('Seu Dinheiro', 'https://www.seudinheiro.com/feed/', 'pt'),
    ('CNBC', 'https://www.cnbc.com/id/100003114/device/rss/rss.html', 'en'),
    ('MarketWatch', 'https://feeds.content.dowjones.io/public/rss/mw_topstories', 'en'),
    ('Yahoo Finance', 'https://finance.yahoo.com/news/rssindex', 'en'),
]
TEMAS = [
    ('Juros & câmbio', r'selic|copom|juros|\bjuro|dólar|dolar|câmbio|cambio|inflaç|ipca|igp|tesouro|banco central|\bbc\b|fed\b|federal reserve|powell|galípolo|galipolo|treasur|yield|rate cut|rate hike|interest rate|inflation|\bcpi\b|fiscal|arcabouço|dívida pública'),
    ('Commodities & cripto', r'petróleo|petroleo|brent|\bwti\b|minério|minerio|\bouro\b|soja|milho|café|cafe\b|commodit|bitcoin|cripto|crypto|ethereum|\boil\b|gold|opep|opec'),
    ('Bolsa & empresas', r'ibovespa|\bbolsa|ações|acoes|\bação\b|b3\b|lucro|balanço|balanco|dividend|proventos|\bjcp\b|\bipo\b|resultado trimestral|fii|fundos imobili|petrobras|vale\b|itaú|itau|bradesco|nubank|embraer|weg\b|s&p|nasdaq|dow jones|stocks?\b|earnings|shares|wall street|nvidia|apple|tesla|microsoft'),
    ('Mundo', r'eua|estados unidos|china|trump|biden|europa|zona do euro|guerra|ucrânia|ucrania|rússia|russia|israel|irã|ira\b|japão|argentina|tarifa|tariff|global|world'),
]


def tema(titulo, lang):
    t = titulo.lower()
    for nome, rx in TEMAS:
        if re.search(rx, t):
            return nome
    return 'Mundo' if lang == 'en' else 'Brasil'


def texto(el, *tags):
    for tag in tags:
        x = el.find(tag)
        if x is not None:
            if x.text and x.text.strip():
                return x.text.strip()
            if x.get('href'):
                return x.get('href')
    return ''


def coletar_noticias():
    log('Notícias…')
    itens, vistos, fontes = [], set(), []
    limite = AGORA - dt.timedelta(hours=48)
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    for fonte, url, lang in FEEDS:
        try:
            raiz = ET.fromstring(baixar(url, tentativas=2))
            nodes = raiz.findall('.//item') or raiz.findall('.//a:entry', ns)
            n = 0
            for it in nodes[:60]:
                tit = html.unescape(re.sub(r'<[^>]+>', '', texto(it, 'title', 'a:title'.replace('a:', '{http://www.w3.org/2005/Atom}')))).strip()
                link = texto(it, 'link', '{http://www.w3.org/2005/Atom}link')
                data = texto(it, 'pubDate', '{http://purl.org/dc/elements/1.1/}date', '{http://www.w3.org/2005/Atom}updated', '{http://www.w3.org/2005/Atom}published')
                if not tit or not link.startswith('http'):
                    continue
                try:
                    quando = parsedate_to_datetime(data) if ',' in data else dt.datetime.fromisoformat(data.replace('Z', '+00:00'))
                    if quando.tzinfo is None:
                        quando = quando.replace(tzinfo=dt.timezone.utc)
                except Exception:
                    quando = AGORA
                if quando < limite:
                    continue
                chave = re.sub(r'\W+', '', tit.lower())[:80]
                if chave in vistos:
                    continue
                vistos.add(chave)
                itens.append({'titulo': tit, 'link': link, 'fonte': fonte, 'data': quando.astimezone(dt.timezone.utc).isoformat(), 'tema': tema(tit, lang)})
                n += 1
            fontes.append(fonte)
            log(f'  ok {fonte}: {n}')
        except Exception as e:
            log(f'  falhou {fonte}: {e}')
    itens.sort(key=lambda x: x['data'], reverse=True)
    return {'atualizado': AGORA.isoformat(), 'fontes': fontes, 'itens': itens[:250]}


if __name__ == '__main__':
    etapas = sys.argv[1:] or ['mercado', 'ativos', 'noticias']
    for nome, fn in (('mercado', coletar_mercado), ('ativos', coletar_ativos), ('noticias', coletar_noticias)):
        if nome not in etapas:
            continue
        try:
            dados = fn()
            if (dados.get('ativos') or dados.get('itens')):
                salvar(nome + '.json', dados)
            else:
                log(f'  {nome}: nada coletado, arquivo não gerado')
        except Exception as e:
            log(f'ERRO em {nome}: {e}')

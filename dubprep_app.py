# -*- coding: utf-8 -*-
"""
DubPrep — Estúdio Completo Offline de Preparação e Auditoria para Dublagem por IA (VoiceStudio)
Pipeline completo de 50 regras em 7 fases ordenadas (zero conflitos, zero cota de IA).
Autossuficiente (.exe), entrega em .txt ou .md em 'Versão final', e auto-atualizável.
"""

import os
import re
import sys
import json
import uuid
import html
import shutil
import ctypes
import difflib
import tempfile
import threading
import subprocess
import unicodedata
import urllib.request
from collections import Counter
from ctypes import wintypes, POINTER, byref, c_wchar_p, c_void_p
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "DubPrep"
APP_VERSION = "1.1.0"
APP_BUILD = 7
VERSION_LABEL = f"{APP_VERSION} | Comp. {APP_BUILD}"
FULL_VERSION_TITLE = f"({VERSION_LABEL})"


def get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_bundled_resource(filename: str) -> str:
    base = getattr(sys, "_MEIPASS", get_app_dir())
    return os.path.join(base, filename)


# ==============================================================================
# 1. REGRAS EDITÁVEIS (regras_tts.json)
# ==============================================================================
DEFAULT_RULES = {
    "update_manifest_url": "",
    "siglas_espacadas": {
        "AMA": "A M A",
        "BBC": "B B C",
        "ICC": "I C C",
        "ACLU": "A C L U",
        "XYZ": "X Y Z",
        "NHS": "N H S",
        "TVA": "T V A",
        "CPA": "C P A",
        "CPF": "C P F",
        "CNPJ": "C N P J",
        "FBI": "F B I",
        "CIA": "C I A",
        "PDF": "P D F",
        "PIB": "P I B",
        "HTTP": "H T T P",
        "HTTPS": "H T T P S",
        "URL": "U R L",
        "DVD": "D V D",
        "USB": "U S B",
    },
    "siglas_faladas": [
        "ONU", "UNESCO", "NASA", "SUS", "OTAN", "ENEM", "AIDS", "FIFA",
        "IBGE", "INSS", "DETRAN", "ANVISA", "SEBRAE", "SENAI", "PROCON",
        "COVID", "SIM", "NAO", "NÃO", "FIM",
    ],
    "abreviacoes": {
        "e.g.": "por exemplo",
        "i.e.": "isto é",
        "vs.": "versus",
        "etc.": "etcétera",
        "etc,": "etcétera,",
        "Dr.": "Doutor",
        "Dra.": "Doutora",
        "Sr.": "Senhor",
        "Sra.": "Senhora",
        "Prof.": "Professor",
        "Profa.": "Professora",
        "Cap.": "Capítulo",
        "Vol.": "Volume",
        "Ex.": "Exemplo",
        "pág.": "página",
        "págs.": "páginas",
        "Fig.": "Figura",
        "Obs.": "Observação",
        "Tel.": "Telefone",
        "Av.": "Avenida",
        "Art.": "Artigo",
        "F. H. A,": "F H A",
        "F. H. A.": "F H A",
        "V. A.": "V A.",
        "U. S. Steel": "United States Steel",
        "U. S. Internal": "United States Internal",
        "J. P. Morgan": "J P Morgan",
        "A. V. Dicey": "A V Dicey",
        "Morgan & Co.": "Morgan e Companhia",
        "Green & Co.": "Green e Companhia",
    },
    "adaptacoes_foneticas": {
        "post hoc ergo propter hoc": "póst hóc érgo própter hóc",
        "laissez-faire": "lessê-fér",
        "status quo": "estátus quô",
        "open market": "ôpen márquet",
        "ad infinitum": "ád infinitum",
        "ex ante": "éx ânte",
        "ex post": "éx póst",
        "de facto": "de fácto",
        "New Deal": "Niu Díu",
        "débâcle": "debácle",
        "handicaps": "hêndicáps",
        "royalties": "róialtis",
        "copyrights": "cópiraits",
        "colleges": "cóledges",
        "college": "cóledge",
        "campi": "câmpi",
        "slogans": "eslôgans",
        "slogan": "eslôgan",
        "superavit": "superávit",
        "McCarthismo": "Macartismo",
        "keynesianos": "keinesianos",
        "keynesianas": "keinesianas",
        "keynesiano": "keinesiano",
        "keynesiana": "keinesiana",
        "Keynes": "Kêines",
        "potlatch": "potlátch",
    },
}

ROMAN_CARDINAL = {
    "XXI": "vinte e um", "XX": "vinte", "XIX": "dezenove", "XVIII": "dezoito",
    "XVII": "dezessete", "XVI": "dezesseis", "XV": "quinze", "XIV": "quatorze",
    "XIII": "treze", "XII": "doze", "XI": "onze", "IX": "nove", "VIII": "oito",
    "VII": "sete", "VI": "seis", "IV": "quatro", "III": "três", "II": "dois",
}

ROMAN_ORDINAL_NAMES = {
    "I": "primeiro", "II": "segundo", "III": "terceiro", "IV": "quarto",
    "V": "quinto", "VI": "sexto", "VII": "sétimo", "VIII": "oitavo",
    "IX": "nono", "X": "décimo", "XI": "onze", "XII": "doze",
    "XIII": "treze", "XIV": "catorze", "XV": "quinze", "XVI": "dezesseis",
    "XVII": "dezessete", "XVIII": "dezoito",
}

MONTH_NAMES = {
    1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril", 5: "maio", 6: "junho",
    7: "julho", 8: "agosto", 9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro",
}

ORDINAL_M = {
    "1": "primeiro", "2": "segundo", "3": "terceiro", "4": "quarto", "5": "quinto",
    "6": "sexto", "7": "sétimo", "8": "oitavo", "9": "nono", "10": "décimo",
}
ORDINAL_F = {
    "1": "primeira", "2": "segunda", "3": "terceira", "4": "quarta", "5": "quinta",
    "6": "sexta", "7": "sétima", "8": "oitava", "9": "nona", "10": "décima",
}

LIGATURES_MAP = {
    "ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "œ": "oe", "æ": "ae",
    "Œ": "OE", "Æ": "AE",
}

FOREIGN_PUNCT_MAP = {
    "。": ". ", "，": ", ", "、": ", ", "！": "! ", "？": "? ", "；": "; ", "：": ": ",
    "「": '"', "」": '"', "『": '"', "』": '"', "《": '"', "》": '"',
    "【": "(", "】": ")", "（": "(", "）": ")", "　": " ",
    "۔": ". ", "،": ", ", "؛": "; ", "؟": "? ", "«": '"', "»": '"',
}

NON_PTBR_SCRIPT_PATTERNS = [
    ("Chinês/Kanji (Han)", re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]+")),
    ("Japonês (Hiragana/Katakana)", re.compile(r"[\u3040-\u309f\u30a0-\u30ff]+")),
    ("Coreano (Hangul)", re.compile(r"[\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]+")),
    ("Cirílico (Russo/etc.)", re.compile(r"[\u0400-\u04ff]+")),
    ("Árabe", re.compile(r"[\u0600-\u06ff]+")),
    ("Grego", re.compile(r"[\u0370-\u03ff]+")),
    ("Hebraico", re.compile(r"[\u0590-\u05ff]+")),
    ("Devanágari (Hindi/etc.)", re.compile(r"[\u0900-\u097f]+")),
    ("Tailandês", re.compile(r"[\u0e00-\u0e7f]+")),
]

PT_PT_TO_BR_STEMS = [
    (r"\b([Ee])conómic(o|a|os|as)\b", r"\1conômic\2"),
    (r"\b([Ss])ócio-económic(o|a|os|as)\b", r"\1ocioeconômic\2"),
    (r"\b([Ff])enómeno(s?)\b", r"\1enômeno\2"),
    (r"\b([Aa])nónim(o|a|os|as)\b", r"\1nônim\2"),
    (r"\b([Aa])utónom(o|a|os|as)\b", r"\1utônom\2"),
    (r"\b([Ii])rónic(o|a|os|as)\b", r"\1rônic\2"),
    (r"\b([Ss])inónim(o|a|os|as)\b", r"\1inônim\2"),
    (r"\b([Tt])ónic(o|a|os|as)\b", r"\1ônic\2"),
    (r"\b([Pp])rémio(s?)\b", r"\1rêmio\2"),
    (r"\b([Ii])ngénu(o|a|os|as)\b", r"\1ngênu\2"),
    (r"\b([Ii])ncómod(o|a|os|as)\b", r"\1ncômod\2"),
    (r"\b([Aa])cadémic(o|a|os|as)\b", r"\1cadêmic\2"),
    (r"\b([Ee])rróne(o|a|os|as)\b", r"\1rrône\2"),
    (r"\b([Tt])elefónic(o|a|os|as)\b", r"\1elefônic\2"),
    (r"\b([Gg])énero(s?)\b", r"\1ênero\2"),
    (r"\b([Aa])nti-séptic(o|a|os|as)\b", r"\1ntisséptic\2"),
    (r"\b([Ii])déia(s?)\b", r"\1deia\2"),
    (r"\b([Aa])uto-suficiente(s?)\b", r"\1utossuficiente\2"),
    (r"\b([Aa])uto-ajuda\b", r"\1utoajuda"),
    (r"\b([Cc])onseqüentemente\b", r"\1onsequentemente"),
    (r"\b([Cc])onseqüência(s?)\b", r"\1onsequência\2"),
    (r"\b([Ff])reqüentemente\b", r"\1requentemente"),
    (r"\b([Ff])reqüência\b", r"\1requência"),
]


# ==============================================================================
# 2. PACOTE ESPECÍFICO DE CAPITALISMO E LIBERDADE (NOTAS + OCR + CAP. 8)
# ==============================================================================
FOOTNOTE_REGEXES = [
    ("dicey_cap2", r"[ \t]*1\s*DICEY\s*A\s*v\s*tO[ \t]*"),
    ("cap3_nota3", r"[ \t]*3\s*A\s*Program\s*for\s*Monetary\s*Stabi/ify\.\s*Op,\s*cit\.,\s*p\.\s*77-99,[ \t]*"),
    ("cap3_nota2", r"[ \t]*2\s*Ver\s*meu\s*livro\s*A\s*Program\s*for\s*Monetary\s*Stability.*?Research\),[ \t]*"),
    ("cap3_nota1", r"[ \t]*1\s*Ver\s*meu\s*livro\s*A\s*Program\s*for\s*Monetary\s*Stability.*?Research\),[ \t]*"),
    ("cap4_nota2", r"[ \t]*2\s*Há\s*consideráveis\s*exceções\s*a\s*tal\s*declaração.*?possibilidades\s*práticas\s*relevantes,[ \t]*"),
    ("cap5_nota1", r"[ \t]*M\s*Pmgram\s*for\s*Monetary\s*Síabi/ity\.\s*Nova\s*York\.\s*Fordham\s*University\s*Press\.\s*1959,\s*p\.\s*23,[ \t]*"),
    ("cap5_nota2", r"[ \t]*2\s*Alguns\s*resultados\s*são\s*mostrados\s*no\s*The\s*Relatiue\s*Stability.*?Credit\)\."),
    ("cap6_fam", r"[ \t]*Não\s*é\s*tão\s*fantástico\s*quanto\s*parece.*?por\s*cujos\s*custos\s*se\s*responsabilizam\."),
    ("cap6_nhs", r"[ \t]*2\s*Um\s*exemplo\s*notável\s*do\s*mesmo\s*efeito.*?Institute\s*of\s*Economic\s*Affairs\.\s*1961,\s*p,[ \t]*"),
    ("cap6_stigler", r"[ \t]*QQ\s*r\s*STIGLER,\s*George\s*J\..*?1950,\s*p\.\s*33,[ \t]*"),
    ("cap6_nota4", r"[ \t]*4\s*Não\s*estou\s*levando\s*em\s*conta\s*o\s*investimento\s*em\s*pesquisa\s*básica\..*?campo\s*mais\s*amplo\s*de\s*debates\."),
    ("cap6_nota5", r"[ \t]*5\s*Utilizarei\s*Ohio\s*em\s*vez\s*de\s*Illinois.*?capítulo\s*VII\."),
    ("cap6_kuznets1", r"[ \t]*O\s*aumento\s*no\s*retomo\s*poderá\s*ser\s*apenas.*?118-137,[ \t]*"),
    ("cap6_becker", r"[ \t]*'Ver\s*BECKER\.\s*G\.\s*S\.\s*\"?\s*Underinvestment.*?1-17,[ \t]*"),
    ("cap6_suecia", r"[ \t]*A\s*despeito\s*desses\s*obstáculos\s*para\s*os\s*empréstimos.*?bancos\s*individuais[ \t]*"),
    ("cap6_xyz", r"[ \t]*10\s*É\s*divertido\s*especular\s*sobre\s*como\s*poderia\s*ser\s*feito.*?dentistas\s*etc,[ \t]*ral[ \t]*"),
    ("cap6_johnson", r"[ \t]*grato\s*a\s*Harry\s*G\.\s*Johnson.*?FRIEDMAN\s*e\s*KUZNETS,\s*loc\s*cit,[ \t]*"),
    ("cap7_becker", r"[ \t]*Numa\s*análise\s*brilhante\s*e\s*penetrante.*?Uni-?versity\s*of\s*Chicago\s*Press\.\s*1957,[ \t]*"),
    ("cap7_nota2", r"[ \t]*2\s*Para\s*evitar\s*mal-entendidos,\s*é\s*preciso\s*observar.*?integração\s*ou\s*segregação,[ \t]*"),
    ("cap8_nutter", r"[ \t]*'NUTTER,\s*G\.\s*Warren\..*?p\.\s*46-65\."),
    ("cap8_wright", r"[ \t]*Comments\s*on\s*the\s*Significance\s*of\s*Labor\s*Unions.*?204\s*2,?\"?\s*116[ \t]*"),
    ("cap8_smith", r"[ \t]*1\s*Wealth\s*ofNations\s*\(1776\)\..*?193U,\s*p\.\s*421,[ \t]*"),
    ("cap9_gell1", r"[ \t]*1\s*GELLHORN\.\s*Walter\..*?p\s*lOb\s*L\s*30[ \t]*"),
    ("cap9_gell2", r"[ \t]*2/bid\.,?\s*p\.\s*140-141\.\s*3/bid\.?\.\s*p\.\s*129-130\."),
    ("cap9_gell4", r"[ \t]*4\s*Para\s*ser\s*justo\s*com\s*Walter\s*Gellhorn.*?(?=Um dos conjuntos)"),
    ("cap9_mitchell", r"[ \t]*116\s*\?\s*so'u°.*?McGraw-Hill\.\s*1937\s*p\s*3-[ \t]*"),
    ("cap9_kessel", r"[ \t]*\"VerKESSEL\..*?Economics[ \t]*"),
    ("cap9_kessel2", r"[ \t]*1\s*Ver\s*KESSEL\..*?Economics[ \t]*"),
    ("cap10_potlatch", r"[ \t]*1\s*Grande\s*festa\s*dos\s*índios\s*americanos.*?\(N,\s*do\s*E\."),
    ("cap10_mill", r"[ \t]*2\s*Principies\s*of\s*Política!\s*Economy.*?p\.\s*751,[ \t]*"),
    ("cap10_tbl", r"[ \t]*Este\s*ponto\s*é\s*tão\s*importante\s*que\s*me\s*parece.*?praticamente\s*o\s*mesmo\s*que\s*o\s*atual,[ \t]*"),
    ("cap11_esc", r"[ \t]*Outro\s*exemplo\s*atual\s*do\s*mesmo\s*tipo\s*de\s*argumento.*?fornecend\s*subsídios\s*a\s*todos,[ \t]*"),
    ("cap12_total", r"[ \t]*Este\s*total\s*é\s*igual\s*aos\s*pagamentos.*?estimativa\s*bem\s*inferior\s*à\s*realidade,[ \t]*"),
    ("cap12_dicey", r"[ \t]*2\s*DICEY,\s*A\.\s*V\.\s*Law\s*and\s*Public\s*Opinion.*?p\.\s*XXXV\."),
]

BOOK_EXACT_FIXES = [
    ("tenha ficado reduzido pelas 1 Mesmo esses comentários", "tenha ficado reduzido pelas restrições. Mesmo esses comentários"),
    ("equilí- 24 brio.", "equilíbrio."),
    ("difícil imaginar 26 como.", "difícil imaginar como."),
    ("British Broadcastina Cnmr>ra. 28 tion,", "British Broadcasting Corporation,"),
    ("O congresso estabeleceu a 48 nal Monetary Commission", "O Congresso estabeleceu a National Monetary Commission"),
    ("relacionados de d\"> ' — l m primeiro lu 64 gar,", "relacionados de dois modos. Em primeiro lugar,"),
    ("comércio completamente livre de 72 mercadorias", "comércio completamente livre de mercadorias"),
    ("nenhum grande 108 efeito no poder", "nenhum grande efeito no poder"),
    ("pagamento da 116 ha certificação.", "pagamento da minha certificação."),
    ("influên- 118 do", "influência"),
    ("redução do número de 138 estudantes admitidos.", "redução do número de estudantes admitidos."),
    ("em 26 de janeiro de 191 do Time,", "em 26 de janeiro de 1959 do Time,"),
    ("Em 193 e 1931,", "Em 1930 e 1931,"),
    ("36 mil dót fjares para casados", "36 mil dólares para casados"),
    ("for 2, dólares, isto significa", "for 2,80 dólares, isto significa"),
    ("praticamente a soma que. após consideradas", "praticamente a soma que, após consideradas"),
    ("no futuro tdkv: ;iv mesmo antes da publicação deste livro).", "no futuro (talvez mesmo antes da publicação deste livro)."),
    ("pontos de vista, : sot se deve", "pontos de vista, isso se deve"),
    ("0_jdefeito", "O defeito"), ("papel1", "papel"), ("livre1", "livre"), ("justificado9", "justificado?"),
    ("potlatch1", "potlátch"), ("9obre", "sobre"), ("5ão", "são"), ("5e o mercado", "Se o mercado"),
    ("L14 ", " "), ("P1 ", " "), ("pelo menos P1 9 rtas áreas,", "pelo menos certas áreas,"),
    ("pelo menos 9 rtas áreas,", "pelo menos certas áreas,"), ("persuadir os 01 tros homens", "persuadir os outros homens"),
    ("reduzido 1 , majS ou menos 4%", "reduzido em mais ou menos 4%"),
    ("reduzido 1, majS ou menos 4%", "reduzido em mais ou menos 4%"),
    ("majS ou menos", "mais ou menos"), ("O outr > a cooperação", "O outro é a cooperação"),
    ("BBC >ra monopólio", "BBC era monopólio"), ("exigir ou ref< uma conformidade", "exigir ou reforçar uma conformidade"),
    ("re->resentação proporcional", "representação proporcional"), ("Mas, uma /ez alcançada", "Mas, uma vez alcançada"),
    ("precisamente a >xistência", "precisamente a existência"), ("arbitrar e pôr * em vigor", "arbitrar e pôr em vigor"),
    ("mesmo — -. .\", iiLvniL l_i vr\\C tempo se percorrido", "mesmo tempo, se percorrido"),
    ("grande desempreg< foi", "grande desemprego, foi"), ("instabilidade in< rente", "instabilidade inerente"),
    ("Federal R< serve System", "Federal Reserve System"), ("impedimento a> crescimento", "impedimento ao crescimento"),
    ("salários < preços", "salários e preços"), ("dos recursos < distorce", "dos recursos e distorce"),
    ("no futuro. /O liberal", "no futuro. O liberal"), ("que este po< seja usado", "que este poder seja usado"),
    ("Problema do padrão -'.. /Historicamente", "Problema do padrão. Historicamente"),
    ("de ser plen< e automático", "de ser pleno e automático"), ("de dinheiro. /Num sistema", "de dinheiro. Num sistema"),
    ("um banc< não tem", "um banco não tem"), ("autojustificação que > Federal", "autojustificação que o Federal"),
    ("a um gru-P° de homens cujos erros — comoreensu/pis nu n5 .-i- *- -'-", "a um grupo de homens cujos erros — compreensíveis ou não —"),
    ("regime nazista. /Em inúmeras", "regime nazista. Em inúmeras"), ("ou lingotes./Durante", "ou lingotes. Durante"),
    ("esbanjado em {utilidades,", "esbanjado em futilidades,"), ("seria gra-H & fácil", "seria gradual e fácil"),
    ("ponto de vista d< que apoiam", "ponto de vista dos que apoiam"), ("certas < pécies de casos", "certas espécies de casos"),
    ("de uma r \\2dade livre;", "de uma sociedade livre;"),
    ("europeu con->deraria como altamente competiti-Como consequência,", "europeu consideraria como altamente competitivo. Como consequência,"),
    ("O Gu//ey *~oal Act", "O Guffey Coal Act"), ("em meados *)s anos 30", "em meados dos anos 30"),
    ("propriedade estatal, * serviços", "propriedade estatal, serviços"),
    ("por n\"16'0 de seus efe'tos- E> mesmo", "por meio de seus efeitos. E mesmo"),
    ("precisam levar a r~~ — -' 120 nos importantes.", "precisam levar a menos importantes."),
    ("política governamenavf16 ea>th of Nations (1776). Livro Primcim i tal é", "política governamental é"),
    ("são as *& que os princípios", "são as de que os princípios"), ("armas , i * í l ue togo caiam", "armas de fogo caiam"),
    ("prática médi-A;.'**\", que reduziu", "prática médica, que reduziu"), ("dominariam > o campo.", "dominariam o campo."),
    ("resultados. .'.- /É difícil", "resultados. É difícil"), ("isto é, do /aissez-/aire.", "isto é, do laissez-faire."),
    ("Tesou- ro com respeito", "Tesouro com respeito"), ("100 dó- lares", "100 dólares"),
    ("governei", "governo"), ("Ací foi votado", "Act foi votado"), ("l'm das leis estaduais", "além das leis estaduais"),
    ("com rernação", "com relação"), ("défi-rt", "déficit"), ("cul- minante", "culminante"),
    ("cri- sés", "crises"), ("co- mércio", "comércio"), ("conse- qüência", "consequência"),
    ("The Bm-ve", "The Brave"), ("HUUSOS,", ""), ("Se te-TIOS que usar", "Se temos que usar"),
    ("reside QQ r na sua conveniência", "reside na sua conveniência"), ("quei-\n\nxo.", "queixo."),
    ("quei- xo.", "queixo."), ("quei-xo.", "queixo."), ("dificuldade de S evitar", "dificuldade de se evitar"),
    ("passos l e 2", "passos 1 e 2"), ("mecanismo l acima", "mecanismo 1 acima"),
    ("capítulo l,", "capítulo 1,"), ("capítulo l ", "capítulo 1 "), ("onde c verá residir", "onde deverá residir"),
    ("poder político t, portanto,", "poder político e, portanto,"), ("concidadãos j tomar providências", "concidadãos a tomar providências"),
    ("efetiva n sentação proporcional", "efetiva representação proporcional"),
    ("uso d presentação proporcional", "uso da representação proporcional"),
    ("D Ijberal consistente", "O liberal consistente"), ("de m danças nas condições", "de mudanças nas condições"),
    ("um p drão de mercadoria", "um padrão de mercadoria"), ("prata — f acompanhado", "prata — foi acompanhado"),
    ("tipo ou c outro,", "tipo ou outro,"), ("utilização d taís recursos", "utilização de tais recursos"),
    ("poder monetário, y Se, por exemplo", "poder monetário. Se, por exemplo"),
    ("de dinheiro, c não ser que", "de dinheiro, a não ser que"), ("relatório anual d 1933:", "relatório anual de 1933:"),
    ("públicos e privados, t bom observar", "públicos e privados, é bom observar"),
    ("a economia m movimento", "a economia em movimento"), ("perda de ca em t l transição.", "perda de capital em tal transição."),
    ("H sde que preencha", "Desde que preencha"), ("instituição m \"\"alidade lucrativa", "instituição sem finalidade lucrativa"),
    ("o que não acontece com relação ao segundo. d raríamos", "o que não acontece com relação ao segundo. Consideraríamos"),
    ("mas o consi- d raríamos", "mas o consideraríamos"), ("d raríamos se pagasse mais caro", "consideraríamos se pagasse mais caro"),
    ("tipo d ação estatal", "tipo de ação estatal"), ("preconceitos — e n para proteger", "preconceitos — e não para proteger"),
    ("expressão s justa\"", "expressão justa\""), ("inclino-me a prever C° s efeitos finais", "inclino-me a prever que os efeitos finais"),
    ("prever C° s efeitos finais", "prever que os efeitos finais"), ("interesses vão t rminar.", "interesses vão terminar."),
    ("requerimentos Q financiamentos", "requerimentos de financiamentos"),
    ("embora não WK\"r\" cia por meio", "embora não menos importantes por meio"),
    ("legislação de impostos f as leis", "legislação de impostos e as leis"),
    ("taxas de P ecos e salários", "taxas de preços e salários"), ("Suponhamos M e numa ocasião", "Suponhamos que numa ocasião"),
    ("não ser-C° aos interesses", "não servem aos interesses"), ("a di-V ão ern que a política", "a direção em que a política"),
    ("a taxa n questão", "a taxa em questão"), ("Certas áreas. m pequenas demais", "Certas áreas são pequenas demais"),
    ("Certas áreas .m pequenas demais", "Certas áreas são pequenas demais"),
    ("deduções pre-t sentemente consideradas", "deduções presentemente consideradas"),
    ("Por exem-D!O,", "Por exemplo,"), ("Por exem-D! O,", "Por exemplo,"),
    ("no fato d que as crianças", "no fato de que as crianças"), ("passadas n Congresso", "passadas no Congresso"),
    ("Departamento de t-omércio", "Departamento de Comércio"), ("°os últimos tempos", "nos últimos tempos"),
    ("financiamen-° de serviços", "financiamento de serviços"), ("levan-- ° ue consideram", "levantar o que consideram"),
    ("liberdade absoluta e' impossível", "liberdade absoluta é impossível"), ("não e esta conclusão", "não é esta conclusão"),
    ("em outra oce sião,1 constitui", "em outra ocasião, constitui"), ("em outra oce sião,", "em outra ocasião,"),
    ("sernpre", "sempre"), ("ase sempre", "quase sempre"), ("'tuação num certo", "situação num certo"),
    ("Internai Revenue", "Internal Revenue"), ("altarnente", "altamente"), ("con-QJÇoes", "condições"),
    ("mclui-los", "incluí-los"), ("podena", "poderia"), ("sena ", "seria "), ("dizend ", "dizendo "),
    ("funde federais", "fundos federais"), ("desta? leis", "destas leis"), ("asjdespesas", "as despesas"),
    ("luv propósitos de evitar", "com o propósito de evitar"), ("desi- Este ponto", "desigualdade. Este ponto"),
    ("consi- Numa", "consideraríamos. Numa"), ("dife- a entre", "diferença entre"),
    ("legi: tura", "legislatura"), ("reponsabilidade", "responsabilidade"),
    ("redução da desi- gualdade.", "redução da desigualdade."), ("redução da desi-  gualdade.", "redução da desigualdade."),
    ("redução da desi-gualdade.", "redução da desigualdade."), ("redução da gualdade.", "redução da desigualdade."),
    ("em ge- Esse seria", "em geral. Esse seria"), ("gru-POS de interesses", "grupos de interesses"),
    ('O.. " inunupono.', "O monopólio."), ('co-""ércio livre', "comércio livre"),
    ("usando téc-de treinamento, limitados para ac tarefas para as quais estão habilita-e reservando",
     "usando técnicos de treinamento limitado para as tarefas para as quais estão habilitados e reservando"),
    ("mudança etc ficarão", "mudança etcétera ficarão"),
    ("e iterações fundamentais na sociedade", "e alterações fundamentais na sociedade"),
]

POST_FIXES_BOOK = [
    ("— Dicey, Mises e Hayek.\n\nHayek e Simons, para mencionar somente alguns —", "— Dicey, Mises, Hayek e Simons, para mencionar somente alguns —"),
    ('\n\n"Revelou-se que Rich não era outro senão', "\n\nRevelou-se que Rich não era outro senão"),
    ('"Minha liberdade de mover meu punho deve ser limitada pela proximidade de seu queixo.', '"Minha liberdade de mover meu punho deve ser limitada pela proximidade de seu queixo."'),
    ('Nós não consideramos "discriminação"\n\n— ou pelo menos não no mesmo sentido negativo —', 'Nós não consideramos "discriminação" — ou pelo menos não no mesmo sentido negativo —'),
    ("mas o consideraríamos consideraríamos se pagasse", "mas o consideraríamos se pagasse"),
    ("regulamentação-detalhe", "regulamentação detalhada"), ("expancionista", "expansionista"),
    ("sair incólumes. As sindicatos", "sair incólumes. As atividades de sindicatos"),
    ("alegaresponsabilidade", "alegada responsabilidade"), ("crítilevantadas", "críticas levantadas"),
    ("proprie-! fde", "propriedade"), ("que nstitui uma lei", "que constitui uma lei"),
    ("satisfeitas pela certificaacho pessoalmente", "satisfeitas pela certificação, acho pessoalmente"),
    ("menos atraenque forçou o público pagar", "menos atraentes; que forçou o público a pagar"),
    ("gran-estabelecimentos", "grandes estabelecimentos"), ("fir-formadas", "firmas formadas"),
    ("ibeleceriam", "estabeleceriam"), ("preferi-a privacidade", "prefeririam a privacidade"),
    ("E assim diante.", "E assim por diante."),
    ("mostrar, por meio de exemplo, há inúmeras", "mostrar, por meio de exemplo, que há inúmeras"),
    ("A ibilidade de qualquer", "A impossibilidade de qualquer"), ("con-todas as possibilidades", "conceber todas as possibilidades"),
    ("é maior argumento", "é o maior argumento"), ("possibilidades experimentação.", "possibilidades de experimentação."),
    ("em favor do mer-lo", "em favor do mercado"), ("variedade de hecimentos", "variedade de conhecimentos"),
    ("impotentes gru-especiais", "impotentes grupos especiais"), ("permite aos consu-lores", "permite aos consumidores"),
    ("atende às suas dades.", "atende às suas necessidades."),
]

CH8_UNSCRAMBLED = (
    'Por um lado, há inúmeras "invenções" que não podem ser patenteadas. O inventor do "supermercado", '
    'por exemplo, prestou um grande benefício a seus semelhantes — pelo qual não pôde pedir recompensa. '
    'Até onde o mesmo tipo de habilidade é exigido para um tipo de invenção como para outro, a existência de patentes '
    'tende a desviar a atividade para invenções que podem ser patenteadas. De outro lado, patentes triviais ou patentes '
    'que teriam uma legalidade dúbia se fossem contestadas num tribunal são frequentemente usadas como um modo de manter '
    'arranjos privados fraudulentos, os quais talvez não pudessem ser mantidos de outro modo.\n\n'
    'Apresentei até agora comentários superficiais sobre um problema difícil e importante. Meu objetivo não foi sugerir '
    'nenhuma solução específica, mas somente mostrar como patentes e cópiraits pertencem a uma classe diferente dos monopólios '
    'governamentais ou apoiados pelo governo e ilustrar o problema de política social que colocam. Uma coisa está clara. '
    'As condições específicas ligadas a patentes e cópiraits — por exemplo, a concessão da proteção da patente por dezessete anos '
    'em vez de qualquer outro período — não constituem uma questão de princípio. É questão a ser determinada por considerações de ordem prática.\n\n'
    'Eu próprio estou inclinado a crer que um período bem menor da proteção da patente seria preferível. Mas trata-se de simples '
    'opiniões sobre uma questão já amplamente estudada e que merece ainda estudos mais detalhados. Não deve, portanto, merecer muito crédito. '
    'Fontes de monopólio. Existem três fontes principais de monopólio: considerações de ordem "técnica", assistência governamental direta e indireta '
    'e conluio privado. 1. Considerações de ordem técnica. Como já observado no capítulo dois, o monopólio pode surgir porque considerações de ordem '
    'técnica tornam mais eficiente ou econômico ter uma só empresa do que muitas delas. O exemplo mais óbvio é o sistema de telefones, sistema de águas '
    'e outros desse tipo numa comunidade individual.\n\n'
    'Infelizmente, não há boa solução para o monopólio técnico. Há somente uma escolha entre três males: monopólio privado não regulamentado; '
    'monopólio privado regulamentado pelo Estado; operação governamental. Parece impossível declarar de modo geral que um desses males é uniformemente '
    'preferível aos outros dois. Conforme já observado no capítulo dois, a grande desvantagem tanto da regulamentação governamental quanto da operação '
    'governamental do monopólio reside no fato de ser altamente difícil de revogar. Como consequência, estou inclinado a crer que o menor dos males é o '
    'monopólio privado não regulamentado — onde for possível tolerá-lo.\n\n'
    'Mudanças dinâmicas muito provavelmente acabariam por miná-lo e há pelo menos alguma chance de que poderão exercer alguma influência por meio de seus efeitos. '
    'E mesmo a curto prazo, haverá sempre número maior de alternativas do que pode parecer à primeira vista. Por isso, as empresas privadas estariam bastante limitadas '
    'quanto à vantagem de manter os preços altos. Além disso, como já vimos, as agências controladoras ou reguladoras tendem frequentemente a cair sob o controle dos '
    'produtores e os preços poderão não ser mais baixos sob regulamentação do que sem ela. Felizmente, as áreas em que as considerações técnicas tornam o monopólio '
    'solução provável ou preferível são muito limitadas. Elas não oferecem nenhuma séria ameaça à preservação de uma economia livre, exceto pela tendência da regulamentação, '
    'introduzida por este mesmo motivo, de se estender para situações em que não se justifica.\n\n'
    '2. Assistência direta e indireta do governo. Provavelmente, a maior fonte de poder do monopólio é a assistência do governo, direta ou indireta. '
    'Numerosos exemplos de assistência do governo razoavelmente direta já foram citados acima. A assistência indireta ao monopólio consiste em medidas tomadas com outros '
    'propósitos que têm como efeito não premeditado a imposição de limitações sobre competidores potenciais de firmas existentes. Talvez os três exemplos mais claros sejam '
    'as tarifas, a legislação de impostos e as leis com respeito às disputas trabalhistas. Obviamente, as tarifas têm sido impostas em grande parte para "protegerem" as '
    'indústrias domésticas, o que significa impor hêndicáps a competidores potenciais.\n\n'
    'Elas sempre interferem com a liberdade de os indivíduos se engajarem em trocas voluntárias. Afinal de contas, o liberal toma o indivíduo, não a nação ou o cidadão de '
    'uma determinada nação, como a sua unidade. Por conseguinte, considera como violação da liberdade o fato de dois cidadãos dos Estados Unidos e da Suíça serem impedidos '
    'de realizar uma troca que seria mutuamente vantajosa — como considera uma violação da liberdade que dois cidadãos dos Estados Unidos sejam impedidos de fazê-lo. '
    'As tarifas não precisam levar ao monopólio. Se o mercado para a indústria protegida é suficientemente grande e as condições técnicas permitem inúmeras firmas, pode haver '
    'competição efetiva interna na indústria têxtil. Mas é claro que as tarifas promovem o monopólio.\n\n'
    'É muito mais fácil a um pequeno número de firmas conspirar para estabelecer preços, e geralmente é mais fácil para empresas do mesmo país entrar em conspiração do que '
    'para empresas situadas em países diferentes. A Inglaterra estava protegida pelo comércio livre durante o século dezenove e os primeiros anos do século vinte contra o '
    'desenvolvimento de monopólios, a despeito do tamanho relativamente pequeno de seu mercado doméstico e o grande porte de algumas firmas. O monopólio tornou-se um problema '
    'bem mais sério na Inglaterra desde que o comércio livre foi abandonado, primeiro após a Primeira Guerra Mundial, e depois, de modo mais amplo, no início da década de 30. '
    'Os efeitos da legislação tributária foram mais indiretos embora não menos importantes.\n\n'
    'Um elemento importante tem sido a associação do imposto de renda'
)


def load_or_create_rules(app_dir: str) -> tuple:
    rules_path = os.path.join(app_dir, "regras_tts.json")
    if not os.path.exists(rules_path):
        with open(rules_path, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_RULES, f, ensure_ascii=False, indent=2)
        return json.loads(json.dumps(DEFAULT_RULES)), rules_path
    try:
        with open(rules_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in DEFAULT_RULES.items():
            if k not in data:
                data[k] = v
            elif isinstance(v, dict) and isinstance(data[k], dict):
                for sk, sv in v.items():
                    data[k].setdefault(sk, sv)
        return data, rules_path
    except Exception:
        return json.loads(json.dumps(DEFAULT_RULES)), rules_path


def find_patches_file(app_dir: str, custom_patch_path: str = "") -> str:
    if custom_patch_path and os.path.exists(custom_patch_path):
        return custom_patch_path
    return ""


def load_ocr_dict(app_dir: str) -> tuple:
    ext_p = os.path.join(app_dir, "dicionario_ocr_ptbr.json")
    bundled = get_bundled_resource("dicionario_ocr_ptbr.json")
    target = ext_p if os.path.exists(ext_p) else (bundled if os.path.exists(bundled) else "")
    if not target:
        return {}, ext_p
    try:
        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Se veio do bundle e não existe externo, copia para o usuário poder editar
        if not os.path.exists(ext_p) and os.path.exists(bundled):
            shutil.copy2(bundled, ext_p)
        return data, ext_p
    except Exception:
        return {}, ext_p


# ==============================================================================
# 3. FUNÇÕES AUXILIARES DAS 50 REGRAS (ZERO CONFLITOS)
# ==============================================================================
def detect_non_ptbr_scripts(text: str) -> list:
    hits = []
    for idx, para in enumerate(p.strip() for p in text.split("\n\n") if p.strip()):
        found = []
        for script_name, pat in NON_PTBR_SCRIPT_PATTERNS:
            matches = pat.findall(para)
            if matches:
                found.append(f"{script_name}: '{matches[0][:20]}'")
        if found:
            hits.append((idx, "; ".join(found), para[:80]))
    return hits


def detect_code_or_formula_hints(text: str) -> list:
    hits = []
    pat = re.compile(r"(?:[A-Za-z]:\\[^\s]+|\b\w+_\w+_\w+\b|\b[a-zA-Z]\s*=\s*[a-zA-Z0-9]+\s*[+\-*/]\s*[a-zA-Z0-9]+)")
    for idx, para in enumerate(p.strip() for p in text.split("\n\n") if p.strip()):
        if para.startswith("#"):
            continue
        m = pat.search(para)
        if m:
            hits.append((idx, m.group(0)[:40]))
    return hits


# ==============================================================================
# 4. CORRETOR ORTOGRÁFICO NATIVO DO WINDOWS (pt-BR OFFLINE)
# ==============================================================================
class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    def __init__(self, guid_str: str):
        b = uuid.UUID(guid_str).bytes_le
        ctypes.memmove(ctypes.addressof(self), b, 16)


KNOWN_PROPER_AND_FOREIGN = {
    "friedman", "milton", "kennedy", "frankenstein", "washington", "colombo",
    "newton", "leibniz", "einstein", "bohr", "shakespeare", "pasternak",
    "whitney", "mccormick", "mccornick", "edison", "ford", "jane", "addams", "adams",
    "florence", "nightingale", "albert", "schweitzer", "amish", "alka-seltzer", "alka", "seltzer",
    "bentham", "dicey", "mises", "hayek", "simons", "henry", "road", "serfdom",
    "robinson", "crusoé", "crusoés", "frederick", "vanderbilt", "field", "anita", "blaine",
    "corliss", "lamont", "friedrich", "engels", "daily", "worker", "wall", "street", "journal",
    "winston", "churchill", "british", "broadcasting", "corporation", "hitler", "adolf",
    "time", "robert", "rich", "brave", "one", "dalton", "johnny", "got", "his", "gun", "trumbo",
    "frank", "king", "forest", "lawn", "walter", "eucken", "interstate", "commerce", "commission",
    "pony", "express", "company", "yellowstone", "national", "park", "grand", "canyon",
    "mental", "deficiency", "act", "federal", "reserve", "system", "board", "lênin", "fort", "knox",
    "comptroller", "currency", "bryan", "cross", "gold", "nelson", "aldrich", "carter", "glass",
    "civil", "war", "banking", "second", "bank", "holiday", "clemenceau", "barry", "goldwater",
    "american", "way", "life", "flow", "hjalmar", "schacht", "schact", "roosevelt",
    "fidel", "castro", "alexander", "morgan", "guaranty", "trust", "eisenhower",
    "manufacturers", "hong", "kong", "luxemburgo", "ohio", "oberlin", "western", "university",
    "yale", "harvard", "northwestern", "beloit", "chicago", "illinois", "virgínia",
    "gary", "becker", "nuremberg", "blues", "liberties", "union", "euclidiano", "euclidiana",
    "warren", "nutter", "george", "stigler", "guffey", "coal", "john", "lewis", "mine", "workers",
    "sherman", "antitrust", "teamster", "teamsters", "teamster's", "communications", "power", "aeronautics",
    "texas", "railroad", "filadélfia", "adam", "smith", "steel", "gellhorn", "connecticut",
    "maryland", "alabama", "indiana", "colúmbia", "certified", "public", "accountant",
    "good", "housekeeping", "consumer", "consumers", "consumer's", "research", "better", "business", "bureau",
    "council", "medical", "education", "hospitals", "cadillac", "áustria", "quiroprática",
    "marx", "stuart", "mill", "social", "security", "administration", "kremlin",
    "association", "monetary", "states", "of", "the", "and", "on", "to", "united",
    "autojustificação", "autofinanciado", "autofinanciador", "autofinanciável", "autogovernadas",
    "desnacionalização", "superinvestir", "superinvestimento", "subinvestimento", "pseudopadrão",
    "equipotentes", "retestagem", "paragovernamental", "hipertricologistas", "extralegais",
    "subalimentação", "submoradia", "redesenvolvimento", "inconversível", "antitruste",
    "macartismo", "quacres", "orçamentais", "redepositar", "etcétera",
}


class WindowsPtBrSpellChecker:
    def __init__(self):
        self.available = False
        self._cache = {}
        try:
            self.ole32 = ctypes.oledll.ole32
            self.ole32.CoInitialize(None)
            clsid = GUID("{7AB36653-1796-484B-BDFA-E74F1DB7C1DC}")
            iid = GUID("{8E018A9D-2415-4677-BF08-794EA61F94BB}")
            self.factory = c_void_p()
            if self.ole32.CoCreateInstance(byref(clsid), None, 1, byref(iid), byref(self.factory)) != 0 or not self.factory:
                return
            f_vtbl = ctypes.cast(self.factory, POINTER(POINTER(c_void_p))).contents
            create_fn = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, c_wchar_p, POINTER(c_void_p))(f_vtbl[5])
            self.checker = c_void_p()
            if create_fn(self.factory, "pt-BR", byref(self.checker)) != 0 or not self.checker:
                return
            c_vtbl = ctypes.cast(self.checker, POINTER(POINTER(c_void_p))).contents
            self._check_fn = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, c_wchar_p, POINTER(c_void_p))(c_vtbl[4])
            self._suggest_fn = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, c_wchar_p, POINTER(c_void_p))(c_vtbl[5])
            self.available = True
        except Exception:
            self.available = False

    def _release(self, ptr: c_void_p):
        if ptr and ptr.value:
            vtbl = ctypes.cast(ptr, POINTER(POINTER(c_void_p))).contents
            ctypes.WINFUNCTYPE(ctypes.c_ulong, c_void_p)(vtbl[2])(ptr)

    def get_suggestions(self, word: str, limit: int = 3) -> list:
        if not self.available:
            return []
        if word in self._cache:
            return self._cache[word]
        enum_str = c_void_p()
        if self._suggest_fn(self.checker, word, byref(enum_str)) != 0 or not enum_str:
            self._cache[word] = []
            return []
        evtbl = ctypes.cast(enum_str, POINTER(POINTER(c_void_p))).contents
        next_fn = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, wintypes.ULONG, POINTER(c_void_p), POINTER(wintypes.ULONG))(evtbl[3])
        suggs = []
        for _ in range(limit):
            s_ptr = c_void_p()
            fetched = wintypes.ULONG()
            if next_fn(enum_str, 1, byref(s_ptr), byref(fetched)) != 0 or fetched.value == 0 or not s_ptr.value:
                break
            suggs.append(ctypes.wstring_at(s_ptr.value))
            self.ole32.CoTaskMemFree(s_ptr)
        self._release(enum_str)
        self._cache[word] = suggs
        return suggs

    def check_text(self, text: str) -> list:
        if not self.available or not text.strip():
            return []
        enum_err = c_void_p()
        if self._check_fn(self.checker, text, byref(enum_err)) != 0 or not enum_err:
            return []
        evtbl = ctypes.cast(enum_err, POINTER(POINTER(c_void_p))).contents
        next_fn = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, POINTER(c_void_p))(evtbl[3])
        errors = []
        while True:
            err = c_void_p()
            if next_fn(enum_err, byref(err)) != 0 or not err or not err.value:
                break
            err_vtbl = ctypes.cast(err, POINTER(POINTER(c_void_p))).contents
            get_st = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, POINTER(wintypes.ULONG))(err_vtbl[3])
            get_ln = ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, POINTER(wintypes.ULONG))(err_vtbl[4])
            st, ln = wintypes.ULONG(), wintypes.ULONG()
            get_st(err, byref(st))
            get_ln(err, byref(ln))
            errors.append((st.value, ln.value, text[st.value:st.value + ln.value]))
            self._release(err)
        self._release(enum_err)
        return errors


# ==============================================================================
# 5. EXTRAÇÃO DE PDF (COM REMOÇÃO DE CABEÇALHOS/RODAPÉS REPETIDOS) E PIPELINE
# ==============================================================================
def extract_input_text(path: str, auto_headers_pdf: bool = True, strip_repeated_hf: bool = True) -> str:
    if path.lower().endswith(".pdf"):
        import pymupdf
        doc = pymupdf.open(path)
        page_lines = []
        first_lines = Counter()
        last_lines = Counter()

        for page in doc:
            lines = [ln.rstrip() for ln in page.get_text("text").splitlines() if ln.strip()]
            # Regra 10: remover número de página isolado no topo/rodapé
            if lines and re.match(r"^\s*\d{1,4}\s*$", lines[0]):
                lines = lines[1:]
            if lines and re.match(r"^\s*\d{1,4}\s*$", lines[-1]):
                lines = lines[:-1]
            if lines:
                first_lines[lines[0].strip()] += 1
                last_lines[lines[-1].strip()] += 1
            page_lines.append(lines)

        # Regra 9: remover cabeçalhos/rodapés repetidos em >= 4 páginas (e >= 15% do livro)
        min_rep = max(4, int(len(doc) * 0.15))
        rep_headers = {k for k, v in first_lines.items() if v >= min_rep and len(k) < 90} if strip_repeated_hf else set()
        rep_footers = {k for k, v in last_lines.items() if v >= min_rep and len(k) < 90} if strip_repeated_hf else set()

        cleaned_pages = []
        for lines in page_lines:
            if lines and lines[0].strip() in rep_headers:
                lines = lines[1:]
            if lines and lines[-1].strip() in rep_footers:
                lines = lines[:-1]
            cleaned_pages.append("\n".join(lines))

        raw = "\n".join(cleaned_pages)
        # Regra 45: gerar cabeçalhos '#' e [pause 1s] automaticamente em PDFs crus
        if auto_headers_pdf and not re.search(r"^#\s+", raw, flags=re.M):
            raw = re.sub(
                r"(?:^|\n)\s*(Introdu[çc][ãa]o)\s*\n",
                r"\n\n# \1\n\n\1. [pause 1s]\n\n",
                raw,
            )
            raw = re.sub(
                r"(?:^|\n)\s*CAP[ÍI]TULO\s+([0-9IVX]+)\s*\n",
                r"\n\n# Capítulo \1\n\nCapítulo \1. [pause 1s]\n\n",
                raw,
                flags=re.IGNORECASE,
            )
        return raw

    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def split_blocks(para_list: list, max_len: int = 780, target_len: int = 700) -> list:
    out = []
    for pr in para_list:
        if pr.startswith("#") or len(pr) <= max_len:
            out.append(pr)
            continue
        sents = re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ý"0-9—])', pr)
        cur = ""
        for sent in sents:
            sent = sent.strip()
            if not sent:
                continue
            if not cur:
                cur = sent
            elif len(cur) + 1 + len(sent) <= target_len:
                cur += " " + sent
            else:
                out.append(cur)
                cur = sent
        if cur:
            out.append(cur)
    return out


def process_full_pipeline(text: str, opts: dict, rules: dict, patch_file: str = "", ocr_dict: dict = None, log_fn=None) -> str:
    def log(msg):
        if log_fn:
            log_fn(msg)

    # ===== FASE 1: Proteção e Sanitização Bruta =====
    tags = []

    def save_tag(m):
        tags.append(m.group(0))
        return f"ZZZTAG{len(tags) - 1}ZZZ"

    # Regra 1: Proteger tags do VoiceStudio
    if opts.get("preservar_guias", True):
        text = re.sub(r"\[(?:pause|voice|style|speed) [^\]]+\]", save_tag, text, flags=re.IGNORECASE)

    # Regra 2: Normalizar Unicode (NFC)
    text = unicodedata.normalize("NFC", text)

    # Regra 3: Remover caracteres invisíveis
    text = text.replace("\u00ad", "").replace("\u00a0", " ").replace("\ufeff", "")
    text = re.sub(r"[\u200b-\u200d\u2060]", "", text)

    # Regra 4: Expandir ligaduras tipográficas
    for k, v in LIGATURES_MAP.items():
        text = text.replace(k, v)

    # Regra 5: Padronizar pontuação tipográfica
    text = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    text = text.replace("–", "—").replace("―", "—").replace("…", "...")

    # Regra 6: Normalizar pontuação de idiomas não latinos (CJK / Árabe)
    if opts.get("idiomas_nao_ptbr", True):
        fp_count = 0
        for src_p, dst_p in FOREIGN_PUNCT_MAP.items():
            if src_p in text:
                fp_count += text.count(src_p)
                text = text.replace(src_p, dst_p)
        if fp_count:
            log(f"Pontuações CJK/estrangeiras normalizadas: {fp_count}")

    # Regra 7: Converter divisores de cena em [pause 1.5s]
    if opts.get("preservar_guias", True):
        div_matches = re.findall(r"(?m)^\s*(?:\*\s*){3,}$|^\s*-{3,}\s*$|^\s*~{3,}\s*$|^\s*_{3,}\s*$", text)
        if div_matches:
            def div_tag(_):
                tags.append("[pause 1.5s]")
                return f"ZZZTAG{len(tags) - 1}ZZZ"
            text = re.sub(r"(?m)^\s*(?:\*\s*){3,}$|^\s*-{3,}\s*$|^\s*~{3,}\s*$|^\s*_{3,}\s*$", div_tag, text)
            log(f"Divisores de cena convertidos em pausa: {len(div_matches)}")

    # Regra 8: Remover símbolos decorativos e emojis
    text = re.sub(r"[◆★☆►▶▸•▪❖●○■□→←⇒⇐✓✔✗✘]", " ", text)

    # ===== FASE 2: Limpeza Estrutural de PDF / Livro =====
    use_book_pkg = opts.get("pacote_livro", True)

    if opts.get("remover_notas", True):
        removed_notes = 0
        for name, pat in FOOTNOTE_REGEXES:
            matches = list(re.finditer(pat, text, flags=re.DOTALL))
            if matches and all(len(m.group(0)) <= 1500 for m in matches):
                removed_notes += len(matches)
                text = re.sub(pat, " ", text, flags=re.DOTALL)
        # Referências isoladas entre parênteses
        text = re.sub(r"\(\s*(?:Op\.?\s*cit\.?|loc\.?\s*cit\.?|ibid\.?)[^)]{0,80}\)", "", text, flags=re.IGNORECASE)
        # Regra 12: Sobrescritos de nota
        text = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰]", "", text)
        # Regra 10: Linhas pontilhadas de sumário
        text = re.sub(r"(?m)^.{1,70}\.{4,}\s*\d{1,4}\s*$", "", text)
        # Regra 11: Avisar ficha catalográfica (ISBN/CDD/CDU)
        if re.search(r"\b(?:ISBN|CDD|CDU|CIP-Brasil)\b", text):
            log("AVISO: Ficha catalográfica (ISBN/CDD/CDU) detectada — revise se deseja removê-la.")
        # Regra 13: Colchetes numéricos [12] que não são tags protegidas
        text = re.sub(r"\[\s*\d{1,3}\s*\]", "", text)
        if removed_notes:
            log(f"Notas de rodapé/bibliografias removidas: {removed_notes}")

    # Regra 14: Remover/avisar URLs e e-mails antes de mexer em pontos e barras
    urls = re.findall(r"https?://\S+|www\.\S+", text, flags=re.IGNORECASE)
    if urls:
        text = re.sub(r"https?://\S+|www\.\S+", "", text, flags=re.IGNORECASE)
        log(f"URLs removidas para fluidez: {len(urls)}")
    emails = re.findall(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", text)
    if emails:
        text = re.sub(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", "", text)
        log(f"E-mails removidos para fluidez: {len(emails)}")

    text = re.sub(r"\s*(# )", r"\n\n\1", text)
    if use_book_pkg:
        for old, new in BOOK_EXACT_FIXES:
            text = text.replace(old, new)

    # ===== FASE 3: Números, Datas, Moedas, Unidades e Matemática (ORDEM CRÍTICA) =====
    if opts.get("simbolos_basicos", True):
        # Regra 15: Datas numéricas completas (dd/mm/aaaa)
        def _repl_date(m):
            d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
            if 1 <= d <= 31 and 1 <= mo <= 12:
                return f"{d} de {MONTH_NAMES[mo]} de {y}"
            return m.group(0)
        text = re.sub(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", _repl_date, text)

        # Regra 16: Horas e durações
        text = re.sub(r"\b(\d{1,2}):(\d{2})\s*h?\b", lambda m: f"{int(m.group(1))} horas e {int(m.group(2))} minutos" if int(m.group(2)) > 0 else f"{int(m.group(1))} horas", text)
        text = re.sub(r"\b(\d+)h(\d{1,2})min\b", r"\1 horas e \2 minutos", text, flags=re.IGNORECASE)
        text = re.sub(r"\b(\d+)h(\d{1,2})m\b", r"\1 horas e \2 minutos", text, flags=re.IGNORECASE)

        # Regra 17: Intervalos de anos
        for old, new in [
            ("1937/38", "1937 a 1938"), ("1929/33", "1929 a 1933"), ("1929/1933", "1929 a 1933"),
            ("1920-21", "1920 a 1921"), ("1929-33", "1929 a 1933"), ("1937-38", "1937 a 1938"),
        ]:
            text = text.replace(old, new)
        text = re.sub(r"\b(1[89]\d{2}|20\d{2})[/-](\d{2,4})\b", r"\1 a \2", text)

        # Regra 19: Moedas compostas (ANTES de '$' isolado e de decimais!)
        text = re.sub(r"R\$\s*(\d+(?:\.\d{3})*),(\d{2})\b", r"\1 reais e \2 centavos", text)
        text = re.sub(r"R\$\s*(\d+(?:\.\d{3})*)", r"\1 reais", text)
        text = re.sub(r"US\$\s*(\d+(?:\.\d{3})*(?:,\d+)?)", r"\1 dólares", text)
        text = re.sub(r"€\s*(\d+(?:\.\d{3})*(?:,\d+)?)", r"\1 euros", text)
        text = re.sub(r"£\s*(\d+(?:\.\d{3})*(?:,\d+)?)", r"\1 libras", text)
        text = text.replace("$", "dólares ")

        # Regra 20: Percentuais e permilagem
        text = re.sub(r"(\d+)\s*%", r"\1 por cento", text)
        text = text.replace("‰", " por mil")

        # Regra 21: Potências, raízes e fórmulas químicas simples
        text = text.replace("m²", " metros quadrados").replace("m³", " metros cúbicos")
        text = text.replace("km²", " quilômetros quadrados").replace("cm²", " centímetros quadrados")
        text = text.replace("H₂O", "H 2 O").replace("CO₂", "C O 2").replace("√", "raiz quadrada de ")

        # Regra 22: Frações comuns
        for frac, ext in [
            ("1/3 da população", "um terço da população"),
            ("1/3", "um terço"), ("2/3", "dois terços"), ("1/2", "um meio"),
            ("1/4", "um quarto"), ("3/4", "três quartos"),
        ]:
            text = re.sub(rf"\b{re.escape(frac)}\b", ext, text)

        # Regra 23: Símbolos matemáticos, jurídicos e de temperatura
        for sym, word in [
            ("°C", " graus Celsius"), ("°F", " graus Fahrenheit"),
            ("§", "parágrafo "), ("±", " mais ou menos "), ("≈", " aproximadamente "),
            ("≠", " diferente de "), ("≤", " menor ou igual a "), ("≥", " maior ou igual a "),
            ("×", " vezes "), ("÷", " dividido por "), ("∞", " infinito "), ("&", " e "),
        ]:
            text = text.replace(sym, word)

        # Regra 25: Ordinais 1º..10º / 1ª..10ª
        text = re.sub(r"\b([1-9]|10)[º°]\b", lambda m: ORDINAL_M.get(m.group(1), m.group(0)), text)
        text = re.sub(r"\b([1-9]|10)ª\b", lambda m: ORDINAL_F.get(m.group(1), m.group(0)), text)

        # Regra 26: Unidades de medida
        for unit, ext in [
            (r"km/h", "quilômetros por hora"), (r"km", "quilômetros"), (r"kg", "quilos"),
            (r"cm", "centímetros"), (r"mm", "milímetros"), (r"mg", "miligramas"), (r"ml", "mililitros"),
            (r"GHz", "gigahertz"), (r"MB", "megabytes"), (r"GB", "gigabytes"), (r"TB", "terabytes"),
        ]:
            text = re.sub(rf"(\d+)\s*{unit}\b", rf"\1 {ext}", text)

        # Regra 24: Faixa numérica com meia-risca/travessão
        text = re.sub(r"\b(\d+)\s*[—–]\s*(\d+)\b", r"\1 a \2", text)

    # ===== FASE 4: Romanos, Abreviações, Siglas e Caixa Alta =====
    if opts.get("romanos_etc", True):
        # Regra 29: Romanos após nomes próprios (reis/papas) -> ordinal/nominal
        def _roman_after_name(m):
            prefix, rom = m.group(1), m.group(2)
            return f"{prefix} {ROMAN_ORDINAL_NAMES.get(rom, rom)}"
        text = re.sub(
            r"\b((?:Dom\s+Pedro|João\s+Paulo|Luís|Henrique|Carlos|Filipe|Bento|Pio|Elizabeth|Jorge|Afonso|Eduardo|Nicolau|Catarina))\s+(XVIII|XVII|XVI|XV|XIV|XIII|XII|XI|IX|VIII|VII|VI|IV|III|II|X|V|I)\b",
            _roman_after_name, text
        )
        # Romanos após século/capítulo/tomo/volume/parte -> cardinal
        for rom, word in ROMAN_CARDINAL.items():
            text = re.sub(rf"\b(século|capítulo|tomo|livro|parte|volume)\s+{rom}\b", rf"\1 {word}", text, flags=re.IGNORECASE)
            text = re.sub(rf"\b{rom}\b", word, text)
        text = re.sub(r"\b(capítulo|tomo|parte)\s+V\b", r"\1 cinco", text, flags=re.IGNORECASE)
        text = re.sub(r"\b(capítulo|tomo|parte)\s+X\b", r"\1 dez", text, flags=re.IGNORECASE)

    # Regra 30: Abreviações editoriais e de tratamento
    if opts.get("fonetica_siglas", True):
        for ab, rep in rules.get("abreviacoes", {}).items():
            text = text.replace(ab, rep)

    # Regra 31 & 32: Siglas soletradas (respeitando siglas faladas) e plurais
    if opts.get("fonetica_siglas", True):
        spoken = {s.upper() for s in rules.get("siglas_faladas", [])}
        for sig, rep in rules.get("siglas_espacadas", {}).items():
            if sig.upper() not in spoken:
                text = re.sub(rf"\b{re.escape(sig)}\b", rep, text)
        text = re.sub(r"\bCDs\b", "C D s", text)
        text = re.sub(r"\bTVs\b", "T V s", text)
        text = re.sub(r"\bPDFs\b", "P D F s", text)

    # ===== FASE 5: Ortografia PT-BR, Fonética e Patches =====
    if opts.get("acentos_pt_br", True):
        for pat, rep in PT_PT_TO_BR_STEMS:
            text = re.sub(pat, rep, text)

    # Regra 36: Suavizar alongamentos extremos (ex.: Nããããão -> Nããão)
    text = re.sub(r"([A-Za-zÀ-ÿ])\1{4,}", r"\1\1\1", text)

    # Regra 36b: Dicionário OCR global PT-BR (seguro para qualquer livro escaneado)
    if opts.get("ocr_global", True) and ocr_dict:
        ocr_hits = 0
        # Ordenar do mais longo para o mais curto para evitar sobreposição
        for wrong, right in sorted(ocr_dict.items(), key=lambda kv: len(kv[0]), reverse=True):
            if wrong in text:
                if " " in wrong or "-" in wrong:
                    cnt = text.count(wrong)
                    if cnt:
                        text = text.replace(wrong, right)
                        ocr_hits += cnt
                else:
                    new_text, cnt = re.subn(rf"\b{re.escape(wrong)}\b", right, text)
                    if cnt:
                        text = new_text
                        ocr_hits += cnt
        if ocr_hits:
            log(f"Dicionário OCR global PT-BR aplicado: {ocr_hits} correção(ões).")

    # Regra 37: Glossário fonético (ordenado do MAIS LONGO para o mais curto p/ evitar conflito)
    if opts.get("fonetica_siglas", True):
        sorted_phon = sorted(rules.get("adaptacoes_foneticas", {}).items(), key=lambda kv: len(kv[0]), reverse=True)
        for term, rep in sorted_phon:
            text = re.sub(rf"\b{re.escape(term)}\b", rep, text, flags=re.IGNORECASE)

    # ===== FASE 6: Limpeza Residual, Diálogos e Blocos VoiceStudio =====
    cleaned_lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            cleaned_lines.append("")
            continue
        if s.startswith("#") and opts.get("preservar_guias", True):
            cleaned_lines.append(re.sub(r"\s+", " ", s))
            continue
        # Regra 39: Ruídos de OCR residuais
        s = re.sub(r"[><|~*\\`_{}^=/]", "", s)
        # Regra 40: Pontuação duplicada e espaçamento
        s = re.sub(r"\.{2,}", ".", s)
        s = re.sub(r",{2,}", ",", s)
        s = re.sub(r"\.,", ".", s)
        s = re.sub(r",\.", ".", s)
        s = re.sub(r"\s+([.,;:?!])", r"\1", s)
        s = re.sub(r"([.,;:?!])([A-Za-zÀ-ÿ])", r"\1 \2", s)
        s = re.sub(r"  +", " ", s).strip()
        cleaned_lines.append(s)

    max_chars = int(opts.get("max_chars", 780))
    target_chars = max(260, max_chars - 80)

    raw_paras = [x for x in cleaned_lines if x]
    if opts.get("unir_e_quebrar", True):
        merged = []
        for para in raw_paras:
            if not merged:
                merged.append(para)
                continue
            prev = merged[-1]
            # Regra 43: Não unir turnos de diálogo iniciados por travessão '—'
            if prev.startswith("#") or para.startswith("#") or para.startswith("—"):
                merged.append(para)
                continue
            # Regra 42: Unir frases/palavras quebradas no meio da frase
            if not re.search(r'[.?!":\])]$', prev) and "ZZZTAG" not in prev[-15:]:
                if prev.endswith("-"):
                    merged[-1] = prev[:-1] + para
                else:
                    merged[-1] = prev + " " + para
            else:
                merged.append(para)
        result = "\n\n".join(split_blocks(merged, max_len=max_chars, target_len=target_chars))
    else:
        result = "\n\n".join(raw_paras)

    # Regra 38: Pacote opcional de patches contextuais + desembaralhamento Cap. 8
    if use_book_pkg:
        if patch_file and os.path.exists(patch_file):
            try:
                patches = json.load(open(patch_file, "r", encoding="utf-8"))
                applied = 0
                for item in patches:
                    if item["old"] in result:
                        result = result.replace(item["old"], item["new"], 1)
                        applied += 1
                if applied:
                    log(f"Correções contextuais aplicadas ({os.path.basename(patch_file)}): {applied}")
            except Exception as exc:
                log(f"Aviso ao ler arquivo de patches: {exc}")

        m_ch8 = re.search(
            r'Por um lado, há inúmeras nções" que não podem ser patenteadas\. O inventor do "supermercaexemplo.*?Um elemento importante tem sido a associação do imposto de renda',
            result,
            flags=re.DOTALL,
        )
        if m_ch8:
            result = result[:m_ch8.start()] + CH8_UNSCRAMBLED + result[m_ch8.end():]
            log("Páginas embaralhadas do Capítulo 8 reordenadas.")

        for old, new in POST_FIXES_BOOK:
            result = result.replace(old, new)

    if opts.get("acentos_pt_br", True):
        for pat, rep in PT_PT_TO_BR_STEMS:
            result = re.sub(pat, rep, result)

    # Regra 27: Números decimais com vírgula (POR ÚLTIMO após moedas/percentuais!)
    if opts.get("decimais_virgula", True):
        dec_count = len(re.findall(r"\d+,\d+", result))
        result = re.sub(r"(\d+),(\d+)", r"\1 vírgula \2", result)
        log(f"Números decimais com vírgula convertidos: {dec_count}")

    # Regra 44: Dividir blocos finais longos somente em fim de frase
    if opts.get("unir_e_quebrar", True):
        final_paras = split_blocks(
            [p.strip() for p in result.split("\n\n") if p.strip()],
            max_len=max_chars + 20,
            target_len=target_chars + 20,
        )
        result = "\n\n".join(final_paras)

    result = re.sub(r"  +", " ", result)

    # Regra 46: Restaurar tags [pause ...] protegidas na Regra 1
    for i, tag in enumerate(tags):
        result = result.replace(f"ZZZTAG{i}ZZZ", tag)

    return result + "\n"


def save_to_versao_final(content: str, base_dir: str, stem_name: str, ext: str, log_fn=None) -> str:
    ext = ext if ext.startswith(".") else f".{ext}"
    final_dir = os.path.join(base_dir, "Versão final")
    os.makedirs(final_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    for item in os.listdir(final_dir):
        src = os.path.join(final_dir, item)
        if not os.path.isfile(src):
            continue
        dst = os.path.join(base_dir, item)
        if os.path.exists(dst):
            b, e = os.path.splitext(item)
            dst = os.path.join(base_dir, f"{b}_anterior_{ts}{e}")
        shutil.move(src, dst)
        if log_fn:
            log_fn(f"Versão anterior movida de 'Versão final' para '{os.path.basename(base_dir)}': {os.path.basename(dst)}")

    out_path = os.path.join(final_dir, f"{stem_name}{ext}")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path


# ==============================================================================
# 6. FASE 7: AUDITORIA SOMENTE LEITURA + COMPARATIVO HTML COM PDF
# ==============================================================================
def audit_final_script(dub_text: str, rules: dict) -> dict:
    spell = WindowsPtBrSpellChecker()
    paras = [p.strip() for p in dub_text.split("\n\n") if p.strip()]
    issues = []
    spell_errors = []

    ignore_words = KNOWN_PROPER_AND_FOREIGN | {
        w.lower()
        for v in rules.get("adaptacoes_foneticas", {}).values()
        for w in re.findall(r"[A-Za-zÀ-ÿ-]+", v)
    }

    for i in range(len(paras) - 1):
        if paras[i].startswith("#") or paras[i + 1].startswith("#"):
            continue
        p_next = re.sub(r"^\s*\[pause [^\]]+\]\s*", "", paras[i + 1])
        tail_w = re.findall(r"[A-Za-zÀ-ÿ]+", paras[i][-60:])
        head_w = re.findall(r"[A-Za-zÀ-ÿ]+", p_next[:60])
        if tail_w and head_w and len(tail_w[-1]) >= 4 and tail_w[-1].lower() == head_w[0].lower():
            issues.append(f"[P{i:03d}] Palavra '{tail_w[-1]}' repetida na fronteira com P{i+1:03d}")
        m_fc = re.search(r"[A-Za-zÀ-ÿ—]", p_next)
        if m_fc and m_fc.group(0).islower():
            issues.append(f"[P{i+1:03d}] Bloco inicia com minúscula '{m_fc.group(0)}' (possível frase partida)")

    for i, p in enumerate(paras):
        if p.startswith("#"):
            continue
        clean = re.sub(r"\s*\[pause [^\]]+\]\s*", " ", p).strip()
        if clean and not re.search(r'[.?!":\])]$', clean):
            issues.append(f"[P{i:03d}] Bloco sem pontuação final: ...{clean[-50:]}")
        for m_rep in re.finditer(r"\b([A-Za-zÀ-ÿ]{3,})\s+\1\b", clean, flags=re.IGNORECASE):
            issues.append(f"[P{i:03d}] Palavra repetida seguida: '{m_rep.group(0)}'")
        if spell.available:
            for st, ln, bad_w in spell.check_text(clean):
                wl = bad_w.lower()
                if len(wl) <= 1 or wl in ignore_words:
                    continue
                if "-" in bad_w:
                    parts = [pt for pt in bad_w.split("-") if pt]
                    if parts and all(not spell.check_text(pt) or pt.lower() in ignore_words for pt in parts):
                        continue
                suggs = ", ".join(spell.get_suggestions(bad_w, 3))
                ctx = clean[max(0, st - 30):min(len(clean), st + ln + 30)]
                spell_errors.append((i, bad_w, suggs, ctx))

    for ch in re.split(r"(?=^# )", dub_text, flags=re.M):
        ch = ch.strip()
        if ch and ch.count('"') % 2 != 0:
            issues.append(f"Aspas ímpares ({ch.count('\"')}) na seção: {ch.splitlines()[0]}")

    return {
        "blocos": len(paras),
        "cabecalhos": sum(1 for p in paras if p.startswith("#")),
        "pausas": len(re.findall(r"\[pause [^\]]+\]", dub_text)),
        "maior_bloco": max((len(p) for p in paras), default=0),
        "spell_active": spell.available,
        "issues": issues,
        "spell_errors": spell_errors,
        "non_ptbr_hits": detect_non_ptbr_scripts(dub_text),
        "code_hints": detect_code_or_formula_hints(dub_text),
    }


def generate_html_comparison(pdf_path: str, final_path: str, out_dir: str, rules: dict) -> str:
    pdf_raw = extract_input_text(pdf_path, auto_headers_pdf=False)
    with open(final_path, "r", encoding="utf-8") as f:
        dub_raw = f.read()

    audit = audit_final_script(dub_raw, rules)

    p_words = [m.group(0).lower() for m in re.finditer(r"[A-Za-zÀ-ÿ0-9]+", pdf_raw)]
    d_clean = re.sub(r"\[pause [^\]]+\]|^#.*$", " ", dub_raw, flags=re.M)
    d_words = [m.group(0).lower() for m in re.finditer(r"[A-Za-zÀ-ÿ0-9]+", d_clean)]

    sm = difflib.SequenceMatcher(None, p_words, d_words, autojunk=False)
    eq = sum(i2 - i1 for tag, i1, i2, _, _ in sm.get_opcodes() if tag == "equal")
    sim = (eq / max(1, len(d_words))) * 100.0

    changes = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        ps = " ".join(p_words[i1:i2])[:140]
        ds = " ".join(d_words[j1:j2])[:140]
        if (i2 - i1) <= 2 and ps.isdigit():
            continue
        changes.append((tag, ps or "(vazio)", ds or "(removido)"))

    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    esc = lambda s: html.escape(str(s))

    rows_issues = "".join(f"<tr><td>{esc(x)}</td></tr>" for x in audit["issues"]) or "<tr><td>Nenhum alerta estrutural!</td></tr>"
    rows_nonpt = "".join(f"<tr><td>P{i:03d}</td><td>{esc(info)}</td><td>{esc(sn)}</td></tr>" for i, info, sn in audit["non_ptbr_hits"]) or "<tr><td colspan='3'>Nenhum trecho em alfabeto não PT-BR detectado.</td></tr>"
    rows_spell = "".join(
        f"<tr><td>P{idx:03d}</td><td style='color:#fca5a5'>{esc(w)}</td><td style='color:#86efac'>{esc(sg)}</td><td>...{esc(cx)}...</td></tr>"
        for idx, w, sg, cx in audit["spell_errors"]
    ) or "<tr><td colspan='4'>Nenhuma palavra desconhecida pelo corretor pt-BR!</td></tr>"
    rows_diff = "".join(
        f"<tr><td>{esc(tg)}</td><td style='color:#fca5a5'>{esc(ps)}</td><td style='color:#86efac'>{esc(ds)}</td></tr>"
        for tg, ps, ds in changes[:600]
    )

    out_html = os.path.join(out_dir, "Relatorio_Comparativo_DubPrep.html")
    doc = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Relatório Comparativo — {APP_NAME} ({VERSION_LABEL})</title>
<style>
body {{ font-family: Segoe UI, sans-serif; background:#0f172a; color:#e2e8f0; padding:24px; }}
.cards {{ display:flex; gap:12px; flex-wrap:wrap; margin:16px 0; }}
.card {{ background:#1e293b; border:1px solid #334155; border-radius:8px; padding:12px 16px; min-width:140px; }}
.num {{ font-size:24px; font-weight:bold; color:#38bdf8; }}
table {{ width:100%; border-collapse:collapse; background:#1e293b; margin-top:12px; font-size:13px; }}
th, td {{ border-bottom:1px solid #334155; padding:8px; text-align:left; }}
th {{ background:#020617; color:#94a3b8; }}
h2 {{ margin-top:28px; color:#38bdf8; font-size:17px; }}
</style></head><body>
<h1>{APP_NAME} {esc(FULL_VERSION_TITLE)} — Relatório Comparativo (50 Regras)</h1>
<p style="color:#94a3b8">Gerado em {esc(now)} &bull; PDF: {esc(os.path.basename(pdf_path))} &bull; Final: {esc(os.path.basename(final_path))}</p>
<div class="cards">
  <div class="card"><div class="num">{audit['blocos']}</div><div>Blocos ({audit['maior_bloco']} máx)</div></div>
  <div class="card"><div class="num">{audit['cabecalhos']} / {audit['pausas']}</div><div>Cabeçalhos # / Pausas</div></div>
  <div class="card"><div class="num">{sim:.2f}%</div><div>Base Idêntica ao PDF</div></div>
  <div class="card"><div class="num">{len(audit['non_ptbr_hits'])}</div><div>Alfabetos Não PT-BR</div></div>
  <div class="card"><div class="num">{len(audit['issues'])}</div><div>Alertas Estruturais</div></div>
  <div class="card"><div class="num">{len(audit['spell_errors'])}</div><div>Avisos Ortografia Windows</div></div>
</div>
<h2>1. Alfabetos Não PT-BR ({len(audit['non_ptbr_hits'])})</h2>
<table><thead><tr><th>Bloco</th><th>Alfabetos</th><th>Amostra</th></tr></thead><tbody>{rows_nonpt}</tbody></table>
<h2>2. Alertas Estruturais ({len(audit['issues'])})</h2>
<table><tbody>{rows_issues}</tbody></table>
<h2>3. Corretor Ortográfico Nativo Windows pt-BR ({len(audit['spell_errors'])})</h2>
<table><thead><tr><th>Bloco</th><th>Palavra</th><th>Sugestões</th><th>Contexto</th></tr></thead><tbody>{rows_spell}</tbody></table>
<h2>4. Amostra de Diferenças PDF vs Roteiro Final ({len(changes)} total, exibindo até 600)</h2>
<table><thead><tr><th>Operação</th><th>PDF Original</th><th>Roteiro Final</th></tr></thead><tbody>{rows_diff}</tbody></table>
</body></html>"""
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(doc)
    return out_html


# ==============================================================================
# 7. AUTO-ATUALIZADOR DO .EXE
# ==============================================================================
def fetch_manifest(source: str) -> dict:
    source = source.strip()
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    with open(source, "r", encoding="utf-8") as f:
        return json.load(f)


def apply_exe_update(new_exe_source: str):
    if not getattr(sys, "frozen", False):
        raise RuntimeError("A auto-substituição só funciona executando a partir do arquivo .exe compilado.")
    current_exe = sys.executable
    tmp_new = os.path.join(tempfile.gettempdir(), "DubPrep_update_new.exe")
    if new_exe_source.startswith(("http://", "https://")):
        urllib.request.urlretrieve(new_exe_source, tmp_new)
    else:
        shutil.copy2(new_exe_source, tmp_new)

    bat_path = os.path.join(tempfile.gettempdir(), "dubprep_self_update.bat")
    bat = f"""@echo off
timeout /t 2 /nobreak >nul
move /y "{tmp_new}" "{current_exe}"
start "" "{current_exe}"
del "%~f0"
"""
    with open(bat_path, "w", encoding="utf-8") as f:
        f.write(bat)
    subprocess.Popen(["cmd", "/c", bat_path], creationflags=0x08000000)
    os._exit(0)


# ==============================================================================
# 8. INTERFACE GRÁFICA (TKINTER DARK)
# ==============================================================================
class DubPrepApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.app_dir = get_app_dir()
        self.rules, self.rules_path = load_or_create_rules(self.app_dir)
        self.ocr_dict, self.ocr_dict_path = load_ocr_dict(self.app_dir)
        self.last_saved_path = ""

        self.title(f"{APP_NAME} {FULL_VERSION_TITLE}")
        self.geometry("850x720")
        self.minsize(760, 650)
        self.configure(bg="#0f172a")

        self._build_ui()

    def _build_ui(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#0f172a")
        style.configure("TLabel", background="#0f172a", foreground="#e2e8f0", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"), foreground="#38bdf8")
        style.configure("Sub.TLabel", font=("Segoe UI", 9), foreground="#94a3b8")
        style.configure("TEntry", fieldbackground="#1e293b", foreground="#f8fafc", insertcolor="#38bdf8", padding=5)
        style.configure("TCheckbutton", background="#0f172a", foreground="#e2e8f0", font=("Segoe UI", 9))
        style.map("TCheckbutton", background=[("active", "#1e293b")])
        style.configure("TRadiobutton", background="#0f172a", foreground="#38bdf8", font=("Segoe UI", 10, "bold"))
        style.map("TRadiobutton", background=[("active", "#0f172a")])
        style.configure("TButton", background="#1e293b", foreground="#f8fafc", font=("Segoe UI", 9, "bold"), padding=(10, 6))
        style.map("TButton", background=[("active", "#334155")])
        style.configure("Accent.TButton", background="#0284c7", foreground="#ffffff", font=("Segoe UI", 9, "bold"), padding=(12, 6))
        style.map("Accent.TButton", background=[("active", "#0369a1")])

        main = ttk.Frame(self, padding=18)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text=f"{APP_NAME} — Estúdio Offline de Roteiros para IA", style="Title.TLabel").pack(anchor="w")
        ttk.Label(main, text=f"Versão {FULL_VERSION_TITLE}", style="Sub.TLabel").pack(anchor="w", pady=(0, 12))

        # Entrada
        f_in = ttk.Frame(main)
        f_in.pack(fill="x", pady=4)
        ttk.Label(f_in, text="Arquivo de entrada (.txt, .md ou .pdf):").pack(anchor="w")
        row_in = ttk.Frame(f_in)
        row_in.pack(fill="x", pady=2)
        self.var_input = tk.StringVar(value="")
        ttk.Entry(row_in, textvariable=self.var_input).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(row_in, text="Escolher...", command=self._pick_input).pack(side="right")

        # Pasta base + Formato final
        f_out = ttk.Frame(main)
        f_out.pack(fill="x", pady=3)
        ttk.Label(f_out, text="Pasta base (mantém apenas o arquivo pronto em 'Versão final'):").pack(anchor="w")
        row_out = ttk.Frame(f_out)
        row_out.pack(fill="x", pady=2)
        default_dub = r"D:\Desktop\Dub" if os.path.exists(r"D:\Desktop\Dub") else self.app_dir
        self.var_outdir = tk.StringVar(value=default_dub)
        ttk.Entry(row_out, textvariable=self.var_outdir).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(row_out, text="Pasta...", command=self._pick_outdir).pack(side="left", padx=(0, 12))

        ttk.Label(row_out, text="Entregar como:").pack(side="left", padx=(4, 4))
        self.var_format = tk.StringVar(value=".md")
        ttk.Radiobutton(row_out, text=".TXT", variable=self.var_format, value=".txt").pack(side="left", padx=2)
        ttk.Radiobutton(row_out, text=".MD", variable=self.var_format, value=".md").pack(side="left", padx=2)

        # Dicionário / patches extra opcional
        f_pat = ttk.Frame(main)
        f_pat.pack(fill="x", pady=3)
        ttk.Label(f_pat, text="Dicionário / patches extra (opcional — .json):").pack(anchor="w")
        row_pat = ttk.Frame(f_pat)
        row_pat.pack(fill="x", pady=2)
        self.var_patch = tk.StringVar(value="")
        ttk.Entry(row_pat, textvariable=self.var_patch).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(row_pat, text="Limpar", command=lambda: self.var_patch.set("")).pack(side="right", padx=(4, 0))
        ttk.Button(row_pat, text="Selecionar...", command=self._pick_patch).pack(side="right")

        # Opções
        opts_frame = ttk.Frame(main)
        opts_frame.pack(fill="x", pady=8)

        self.opt_guias = tk.BooleanVar(value=True)
        self.opt_notas = tk.BooleanVar(value=True)
        self.opt_pacote_livro = tk.BooleanVar(value=True)
        self.opt_acentos = tk.BooleanVar(value=True)
        self.opt_ocr_global = tk.BooleanVar(value=True)
        self.opt_simbolos = tk.BooleanVar(value=True)
        self.opt_decimais = tk.BooleanVar(value=True)
        self.opt_romanos = tk.BooleanVar(value=True)
        self.opt_fonetica = tk.BooleanVar(value=True)
        self.opt_nao_ptbr = tk.BooleanVar(value=True)
        self.opt_blocos = tk.BooleanVar(value=True)
        self.opt_spell = tk.BooleanVar(value=True)
        self.var_max_chars = tk.StringVar(value="780")

        checks = [
            (self.opt_guias, "Fase 1: Proteger guias VoiceStudio (# e [pause ...]), divisores de cena, ligaduras e invisíveis"),
            (self.opt_notas, "Fase 2: Remover notas, sobrescritos, URLs, e-mails, sumários pontilhados e cabeçalhos repetidos de PDF"),
            (self.opt_simbolos, "Fase 3: Converter datas, horas, intervalos, moedas (R$/US$/€/£/$), %, ‰, potências, frações, unidades e ordinais"),
            (self.opt_decimais, "Fase 3 (final): Converter números decimais com vírgula (2,80 -> 2 vírgula 80 | 23,5 -> 23 vírgula 5)"),
            (self.opt_romanos, "Fase 4: Romanos por contexto (Dom Pedro II -> segundo | século XIX -> dezenove)"),
            (self.opt_fonetica, "Fase 4–5: Abreviações, siglas soletradas vs. faladas, plurais e glossário fonético (regras_tts.json)"),
            (self.opt_acentos, "Fase 5: Acentuação PT-PT -> PT-BR, tremas antigos e suavização de alongamentos extremos"),
            (self.opt_ocr_global, f"Fase 5: Dicionário OCR global PT-BR padrão base ({len(self.ocr_dict)} regras seguras)"),
            (self.opt_pacote_livro, "Fase 5: Aplicar dicionário/patches extra (se selecionado acima)"),
            (self.opt_nao_ptbr, "Fase 1 e 7: Normalizar pontuação CJK/árabe e alertar alfabetos não PT-BR por bloco (Pxxx)"),
            (self.opt_blocos, "Fase 6: Separar diálogos (—), unir frases partidas e dividir blocos longos (máx. chars):"),
            (self.opt_spell, "Fase 7: Auditoria completa (aspas, repetições, códigos) + corretor ortográfico Windows pt-BR"),
        ]
        for idx, (var, label) in enumerate(checks):
            row = ttk.Frame(opts_frame)
            row.pack(fill="x", anchor="w", pady=1)
            ttk.Checkbutton(row, text=label, variable=var).pack(side="left")
            if idx == 10:
                ttk.Entry(row, textvariable=self.var_max_chars, width=6).pack(side="left", padx=6)

        # Botões
        btns = ttk.Frame(main)
        btns.pack(fill="x", pady=8)
        self.btn_run = ttk.Button(btns, text="▶ Gerar Roteiro Final (.TXT / .MD)", command=self._start_process, style="Accent.TButton")
        self.btn_run.pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Comparar com PDF (HTML)", command=self._run_pdf_compare).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Editar Regras TTS", command=self._open_rules).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Editar OCR Global", command=self._open_ocr_dict).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Abrir 'Versão final'", command=self._open_final_folder).pack(side="left", padx=(0, 6))
        ttk.Button(btns, text="Atualizar App", command=self._check_update).pack(side="right")

        # Log
        ttk.Label(main, text="Console de execução e auditoria:").pack(anchor="w")
        self.txt_log = tk.Text(
            main, height=10, bg="#1e293b", fg="#e2e8f0",
            insertbackground="#38bdf8", font=("Consolas", 9), relief="flat", padx=8, pady=8
        )
        self.txt_log.pack(fill="both", expand=True, pady=(4, 0))
        self._log(f"{APP_NAME} {FULL_VERSION_TITLE} iniciado (50 regras em 7 fases).")
        self._log(f"Regras TTS ativas: {self.rules_path}")

    def _log(self, msg: str):
        self.txt_log.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
        self.txt_log.see("end")

    def _pick_input(self):
        p = filedialog.askopenfilename(
            title="Selecione o arquivo de entrada (.txt, .md ou .pdf)",
            filetypes=[("Texto, Markdown ou PDF", "*.txt *.md *.pdf"), ("Todos os arquivos", "*.*")],
        )
        if p:
            self.var_input.set(p)

    def _pick_outdir(self):
        p = filedialog.askdirectory(title="Selecione a pasta base (ex.: D:\\Desktop\\Dub)")
        if p:
            self.var_outdir.set(p)

    def _pick_patch(self):
        p = filedialog.askopenfilename(
            title="Selecione um arquivo JSON de patches contextuais",
            filetypes=[("JSON Patches", "*.json"), ("Todos", "*.*")],
        )
        if p:
            self.var_patch.set(p)

    def _open_rules(self):
        os.startfile(self.rules_path)

    def _open_ocr_dict(self):
        if not os.path.exists(self.ocr_dict_path):
            with open(self.ocr_dict_path, "w", encoding="utf-8") as f:
                json.dump({}, f, ensure_ascii=False, indent=2)
        os.startfile(self.ocr_dict_path)

    def _open_final_folder(self):
        final_dir = os.path.join(self.var_outdir.get().strip(), "Versão final")
        os.makedirs(final_dir, exist_ok=True)
        os.startfile(final_dir)

    def _start_process(self):
        in_path = self.var_input.get().strip()
        out_dir = self.var_outdir.get().strip()
        ext = self.var_format.get().strip() or ".txt"
        patch_path = self.var_patch.get().strip()

        if not in_path or not os.path.exists(in_path):
            messagebox.showwarning(APP_NAME, "Selecione um arquivo de entrada válido (.txt, .md ou .pdf).")
            return
        if not out_dir:
            messagebox.showwarning(APP_NAME, "Selecione a pasta base de saída.")
            return

        self.rules, _ = load_or_create_rules(self.app_dir)
        self.ocr_dict, _ = load_ocr_dict(self.app_dir)
        opts = {
            "preservar_guias": self.opt_guias.get(),
            "remover_notas": self.opt_notas.get(),
            "pacote_livro": self.opt_pacote_livro.get(),
            "acentos_pt_br": self.opt_acentos.get(),
            "ocr_global": self.opt_ocr_global.get(),
            "simbolos_basicos": self.opt_simbolos.get(),
            "decimais_virgula": self.opt_decimais.get(),
            "romanos_etc": self.opt_romanos.get(),
            "fonetica_siglas": self.opt_fonetica.get(),
            "idiomas_nao_ptbr": self.opt_nao_ptbr.get(),
            "unir_e_quebrar": self.opt_blocos.get(),
            "max_chars": int(self.var_max_chars.get() or 780),
        }

        self.btn_run.config(state="disabled")
        self._log(f"Iniciando pipeline de 50 regras: {os.path.basename(in_path)} -> {ext.upper()}")

        def worker():
            try:
                raw = extract_input_text(in_path, auto_headers_pdf=opts["preservar_guias"], strip_repeated_hf=opts["remover_notas"])
                out_text = process_full_pipeline(
                    raw, opts, self.rules, patch_file=patch_path, ocr_dict=self.ocr_dict,
                    log_fn=lambda m: self.after(0, self._log, m),
                )
                raw_stem = os.path.splitext(os.path.basename(in_path))[0]
                stem = raw_stem if raw_stem.endswith("_Dublagem_IA") else f"{raw_stem}_Dublagem_IA"
                saved = save_to_versao_final(
                    out_text, out_dir, stem, ext,
                    log_fn=lambda m: self.after(0, self._log, m),
                )
                self.last_saved_path = saved

                if self.opt_nao_ptbr.get():
                    non_pt = detect_non_ptbr_scripts(out_text)
                    if non_pt:
                        self.after(0, self._log, f"AVISO: {len(non_pt)} bloco(s) com alfabetos não PT-BR:")
                        for b_idx, info, _ in non_pt[:10]:
                            self.after(0, self._log, f"  [P{b_idx:03d}] {info}")
                    else:
                        self.after(0, self._log, "Alfabetos não PT-BR: nenhum trecho CJK/cirílico/árabe/grego detectado.")

                if self.opt_spell.get():
                    audit = audit_final_script(out_text, self.rules)
                    self.after(
                        0, self._log,
                        f"Auditoria: {audit['blocos']} blocos (máx {audit['maior_bloco']} chars) | "
                        f"{audit['cabecalhos']} '#' | {audit['pausas']} [pause] | "
                        f"{len(audit['issues'])} alerta(s) | {len(audit['spell_errors'])} ortografia Windows | "
                        f"{len(audit['code_hints'])} trecho(s) tipo código/fórmula"
                    )
                    for iss in audit["issues"][:5]:
                        self.after(0, self._log, f"  Alerta: {iss}")
                    if audit["spell_errors"]:
                        amostra = ", ".join(f"'{w}' (P{i:03d})" for i, w, _, _ in audit["spell_errors"][:8])
                        self.after(0, self._log, f"  Ortografia amostra: {amostra}")

                self.after(0, self._log, f"PRONTO! Entregue em: {saved}")
                self.after(0, lambda: messagebox.showinfo(APP_NAME, f"Arquivo final entregue com sucesso em:\n{saved}"))
            except Exception as exc:
                self.after(0, self._log, f"ERRO: {exc}")
                self.after(0, lambda: messagebox.showerror(APP_NAME, str(exc)))
            finally:
                self.after(0, lambda: self.btn_run.config(state="normal"))

        threading.Thread(target=worker, daemon=True).start()

    def _run_pdf_compare(self):
        out_dir = self.var_outdir.get().strip() or self.app_dir
        final_dir = os.path.join(out_dir, "Versão final")
        final_file = self.last_saved_path
        if not final_file or not os.path.exists(final_file):
            if os.path.exists(final_dir):
                candidates = [os.path.join(final_dir, f) for f in os.listdir(final_dir) if f.lower().endswith((".txt", ".md"))]
                if candidates:
                    final_file = candidates[0]
        if not final_file or not os.path.exists(final_file):
            final_file = filedialog.askopenfilename(
                title="Selecione o roteiro final (.txt ou .md)",
                filetypes=[("Texto ou Markdown", "*.txt *.md")],
            )
            if not final_file:
                return

        default_pdf = r"D:\Desktop\Capitalismo_e_Liberdade_diagramado.pdf"
        pdf_path = default_pdf if os.path.exists(default_pdf) else filedialog.askopenfilename(
            title="Selecione o PDF original para comparar",
            filetypes=[("PDF", "*.pdf")],
        )
        if not pdf_path or not os.path.exists(pdf_path):
            return

        self._log(f"Gerando relatório comparativo HTML com {os.path.basename(pdf_path)} ...")
        try:
            rep = generate_html_comparison(pdf_path, final_file, out_dir, self.rules)
            self._log(f"Relatório HTML salvo em: {rep}")
            os.startfile(rep)
        except Exception as exc:
            self._log(f"Erro no comparativo: {exc}")
            messagebox.showerror(APP_NAME, str(exc))

    def _check_update(self):
        self.rules, _ = load_or_create_rules(self.app_dir)
        manifest_src = self.rules.get("update_manifest_url", "").strip()
        if not manifest_src:
            manifest_src = filedialog.askopenfilename(
                title="Selecione update_manifest.json (ou defina 'update_manifest_url' em regras_tts.json)",
                filetypes=[("JSON Manifest", "*.json")],
            )
            if not manifest_src:
                return
        try:
            data = fetch_manifest(manifest_src)
            remote_build = int(data.get("build", 0))
            remote_ver = data.get("version", "?")
            exe_src = data.get("exe_url") or data.get("exe_path")
            if remote_build <= APP_BUILD:
                messagebox.showinfo(APP_NAME, f"Você já está na versão mais recente {FULL_VERSION_TITLE}.")
                return
            if not exe_src:
                messagebox.showwarning(APP_NAME, "Manifesto sem campo 'exe_url' ou 'exe_path'.")
                return
            if messagebox.askyesno(
                APP_NAME,
                f"Nova versão disponível: ({remote_ver} | Comp. {remote_build})\n\nDeseja atualizar agora?",
            ):
                apply_exe_update(exe_src)
        except Exception as exc:
            messagebox.showerror(APP_NAME, f"Falha ao verificar atualização:\n{exc}")


if __name__ == "__main__":
    app = DubPrepApp()
    app.mainloop()

"""
Adım 3: Kötü yorumların (1-2 yıldız) metinlerini şikâyet temalarına ayırır.

Yöntem: Kural tabanlı anahtar kelime sınıflandırması (Portekizce). Metin küçük harfe çevrilir ve aksanlar
kaldırılır ("não" → "nao"). Bir yorum birden fazla temaya girebilir (çok etiketli); ayrıca öncelik sırasına göre
tek bir "ana tema" atanır. Kurallar şeffaf ve denetlenebilir olsun diye makine öğrenmesi yerine bu yöntem seçildi.

Doğrulama: Kurallar 60 yorumluk bir ayarlama örnekleminde düzeltildi; nihai isabet, ayarlamada hiç kullanılmamış
ikinci bir 60 yorumluk örneklemde (holdout) elle etiketlenerek ölçüldü (outputs/yorum_dogrulama_holdout_etiketli.csv).

Çıktılar
  outputs/yorum_temalari.csv          tema × (tüm kötü yorumlar / geç / zamanında / sepet tipi) payları
  outputs/yorum_temalari_ornekler.csv tema başına örnek yorumlar (doğrulama ve rapor için)
  outputs/yorum_dogrulama_orneklem.csv kuralları ayarlamak için kullanılan 60 yorum (ayarlama örneklemi)
  outputs/yorum_dogrulama_sonuc.csv    holdout isabet ölçümleri (precision, recall)

Çalıştırma:  python scripts/03_yorum_temalari.py
"""
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, connect, save  # noqa: E402

# Öncelik sırası önemlidir: ana tema, listede ilk eşleşen temadır.
# "Eksik ürün" ve "Yanlış ürün", "Ürün hiç gelmedi"den önce gelir: "2 aldım, 1 geldi, diğerini almadım"
# veya "aldığımı almadım, başka ürün geldi" yorumları hiç gelmedi değil, bu temalardır.
THEMES: dict[str, list[str]] = {
    "Eksik ürün / parçalı teslimat": [
        r"(recebi|veio|chegou|chegaram|entregaram|enviaram|entregue|me entregaram) (apenas|somente|so) "
        r"(um|uma|1|2|3|dois|duas|metade|parte|o|a)",
        r"(so|apenas|somente) (recebi|veio|chegou|chegaram|me entregaram)",
        r"(so|apenas|somente) (um|uma|1|2|02)(?! dia| mes| semana)",
        r"faltando", r"falt(ou|a) (um|uma|o|a|1|peca|item|produto|receber)", r"i[nm]complet", r"um dos (produtos|itens)",
        r"um deles", r"(o restante|restante do)", r"outra parte", r"separad", r"item por item", r"uma so vez",
        r"nao veio (o|a|os|as) (?!produto|pedido|mercadoria|encomenda)", r"nao vindo", r"veio sem", r"sem (a |o )?peca",
    ],
    "Yanlış / farklı ürün": [
        r"errad", r"(produto|item|cor|modelo|tamanho) diferente", r"diferente d(o|a|e) (foto|anuncio|produto|pedido|que|site|comprad|imagem)",
        r"outro produto", r"outra cor", r"outra marca", r"outro modelo", r"nao (e|era) (o|a) (que|mesm)", r"nao corresponde",
        r"trocad", r"nao condiz", r"falsificad", r"nao original", r"(recebi|enviaram|entregou|entregaram|veio|venhor?) outr",
        r"outra coisa", r"desacordo",
    ],
    "Ürün hiç gelmedi": [
        r"nao (recebi|recebemos|chegou|foi entregue|foi entregado)", r"ainda n(ao)? (recebi|chegou|foi)", r"n (chegou|recebi)",
        r"nunca chegou", r"aguardando (a )?entrega", r"continuo (no )?aguard", r"cade (o|meu) (produto|pedido)",
        r"produto nao (foi )?(chegou|entregue)", r"nada (do (meu )?produto|de chegar|foi entregue)",
        r"(ate agora|ate hoje|ate o momento),? nada", r"esperando (o|meu) produto", r"aguard(o|ando) (o |meu )?produto",
        r"nao (me )?entregaram", r"q(ue)?ro receber", r"nao o recebi", r"(consta|rastreio|status).{0,40}entregue",
        r"roubad", r"extraviad", r"assim q(ue)? receber", r"ate que o produto seja entregue",
    ],
    "Gecikme": [r"atras", r"demor", r"prazo", r"lentid", r"pontualidade", r"chegou tarde", r"tarde demais",
                r"data (da|de) entrega", r"rapidez"],
    "Hasarlı / kusurlu ürün": [
        r"quebrad", r"defeit", r"danificad", r"nao funciona", r"parou de funcionar", r"estragad", r"riscad",
        r"amassad", r"violad", r"trincad", r"lascad", r"rasgad", r"furad", r"vazad", r"derret", r"rachad", r"avariad",
        r"nao (esta )?reconhec", r"manch",
    ],
    "Kargo hizmeti (şubeden teslim, kurye)": [
        r"correio", r"retirar", r"buscar (a|o|na|no)", r"transportad", r"entregador", r"agencia",
    ],
    "Kalite / beklentiyi karşılamadı": [
        r"qualidade", r"material", r"fragil", r"fraco", r"fino", r"pequen", r"nao gostei", r"pessimo produto",
        r"deixou a desejar", r"nao recomendo", r"nao vale", r"expectativ", r"porcaria", r"horrivel", r"feio",
    ],
    "İletişim / iade / iptal": [
        r"contato", r"respost", r"respond", r"reembols", r"devolu", r"devolv", r"estorn", r"cancel", r"atendimento",
        r"sac", r"dinheiro", r"retorno", r"reclama", r"ressarc", r"proceder", r"solucao", r"posicao", r"justica",
    ],
    "Genel olumsuz (ayrıntı yok)": [r"pessim", r"ruim", r"insatisf", r"decepc", r"odiei", r"lament"],
}
COMPILED = {k: re.compile("|".join(v)) for k, v in THEMES.items()}


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKD", str(text).lower()).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip()


def classify(text: str) -> list[str]:
    return [k for k, rx in COMPILED.items() if rx.search(text)]


FULFILMENT = {"Ürün hiç gelmedi", "Eksik ürün / parçalı teslimat"}  # "teslimat tamamlanmadı" ailesi


def evaluate() -> None:
    """Elle etiketlenmiş holdout yorumlarını (data/manual/) mevcut kurallarla sınıflandırıp karşılaştırır.

    Holdout, kurallar ayarlanırken hiç görülmemiş 60 yorumdur. Yorum metinleri etiket dosyasında saklandığı için
    sonuç örnekleme ya da analiz penceresi değişse de aynı yorumlar üzerinden ölçülür.
    """
    labels_path = ROOT / "data" / "manual" / "yorum_holdout_etiketleri.csv"
    if not labels_path.exists():
        print("  (elle etiket dosyası yok, doğrulama atlandı)")
        return
    m = pd.read_csv(labels_path, encoding="utf-8-sig")
    m["main_theme"] = m.review_comment.map(normalize).map(classify).map(lambda t: t[0] if t else "Sınıflandırılamadı")
    predicted = m[m.main_theme != "Sınıflandırılamadı"]
    labelable = m[m.manual_theme != "Diğer / sınıflandırılamaz"]
    fam = lambda s: s.where(~s.isin(FULFILMENT), "Teslimat tamamlanmadı")  # noqa: E731
    res = pd.DataFrame([{
        "sample_size": len(m),
        "predicted": len(predicted),
        "correct": int((predicted.main_theme == predicted.manual_theme).sum()),
        "precision": round((predicted.main_theme == predicted.manual_theme).mean(), 4),
        "precision_family": round((fam(predicted.main_theme) == fam(predicted.manual_theme)).mean(), 4),
        "labelable": len(labelable),
        "recall": round((labelable.main_theme == labelable.manual_theme).mean(), 4),
    }])
    save(res, "yorum_dogrulama_sonuc")
    save(m[["order_id", "manual_theme", "main_theme", "review_comment"]], "yorum_dogrulama_holdout_etiketli")
    print("Doğrulama (holdout):", res.to_dict("records")[0])


def main() -> None:
    with connect() as conn:
        df = pd.read_sql_query(
            """SELECT order_id, review_score, review_comment, is_late, n_items, n_sellers
               FROM order_fact
               WHERE in_window = 1 AND is_valid_delivery = 1 AND review_score <= 2""", conn)
    total_bad = len(df)
    df = df[df.review_comment.notna() & (df.review_comment.str.strip().str.len() > 2)].copy()
    df["text"] = df.review_comment.map(normalize)
    df["themes"] = df.text.map(classify)
    df["main_theme"] = df.themes.map(lambda t: t[0] if t else "Sınıflandırılamadı")
    df["basket"] = pd.cut(df.n_sellers.fillna(1) * 10 + df.n_items.fillna(1).clip(upper=2), [0, 11, 12, 1e9],
                          labels=["Tek kalem", "Tek satıcı, çok kalem", "Birden fazla satıcı"])

    groups = {
        "all": df,
        "late": df[df.is_late == 1],
        "on_time": df[df.is_late == 0],
        "single_item": df[df.basket == "Tek kalem"],
        "multi_item_single_seller": df[df.basket == "Tek satıcı, çok kalem"],
        "multi_seller": df[df.basket == "Birden fazla satıcı"],
    }
    rows = []
    for theme in list(THEMES) + ["Sınıflandırılamadı"]:
        row = {"theme": theme}
        for g, d in groups.items():
            if theme == "Sınıflandırılamadı":
                row[f"{g}_mention_share"] = round((d.main_theme == theme).mean(), 4)
            else:
                row[f"{g}_mention_share"] = round(d.themes.map(lambda t: theme in t).mean(), 4)
            row[f"{g}_main_share"] = round((d.main_theme == theme).mean(), 4)
        rows.append(row)
    res = pd.DataFrame(rows)
    meta = pd.DataFrame([{
        "theme": "_N (yorumlu kötü değerlendirme sayısı)",
        **{f"{g}_mention_share": len(d) for g, d in groups.items()},
        **{f"{g}_main_share": len(d) for g, d in groups.items()},
    }])
    res = pd.concat([res, meta], ignore_index=True)
    save(res, "yorum_temalari")

    ex = (df[df.main_theme != "Sınıflandırılamadı"].sample(frac=1, random_state=42)
          .groupby("main_theme").head(5)
          .sort_values("main_theme")[["main_theme", "review_score", "is_late", "review_comment"]])
    save(ex, "yorum_temalari_ornekler")
    sample = df.sample(60, random_state=2024)[["order_id", "review_score", "is_late", "review_comment", "main_theme"]]
    save(sample, "yorum_dogrulama_orneklem")

    evaluate()

    print(f"Kötü yorum (1-2 yıldız): {total_bad:,} | metin içeren: {len(df):,} ({len(df) / total_bad:.0%})")
    show = res[["theme", "all_mention_share", "all_main_share", "late_main_share", "on_time_main_share",
                "multi_seller_mention_share"]]
    print(show.to_string(index=False))


if __name__ == "__main__":
    main()

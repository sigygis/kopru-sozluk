# Köprü Sözlük

İnternetsiz çalışan İngilizce ⇄ Türkçe sözlük. Telefonda ana ekrana eklenince uygulama gibi açılır.

- ~180.000 İngilizce, ~190.000 Türkçe kelime ve ifade
- İngilizce kelimelerde anlamlar bağlama göre ayrılır (Wiktionary çeviri tabloları), alan etiketleriyle (Hukuk, Tıp, Denizcilik, Argo…)
- Türkçe kelimelerde İngilizce karşılıklar ve Türkçe tanım
- Yazarken öneriler, yazım hatasında yakın kelime, çekimli halden köke gitme (tendered → tender, demagojiden → demagoji)
- İlk açılıştan sonra internet gerekmez

## Veri
- [Türkçe WordNet KeNet](https://github.com/StarlangSoftware/TurkishWordNet) ve Princeton WordNet 3.1 bağlantıları (CC BY-SA)
- Elle yazılmış ~950 ek karşılık (sık kullanılıp başka kaynakta bulunmayan kelimeler)
- WordNet'te olup Türkçesi hiçbir kaynakta bulunmayan kelimeler için [Helsinki-NLP opus-mt-tc-big-en-tr](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-tr) ile otomatik çeviri (uygulamada "kontrol edilmemiş" diye işaretli)
- [Wiktionary](https://www.wiktionary.org) İngilizce ve Türkçe sürümleri, [kaikki.org](https://kaikki.org) üzerinden (CC BY-SA 4.0)
- [FreeDict eng-tur / tur-eng](https://freedict.org) (GPL-2.0-or-later)

`tools/` klasöründe verinin nasıl üretildiği var.

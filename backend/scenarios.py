"""Senaryo tanımları.

Her senaryo; karakter profili, başlangıç skorları, zorunlu kriterler,
kırmızı çizgiler ve **gizli kilitler** (deterministik ikna tavanları) içerir.

`anahtarlar` alanları ASCII'ye katlanmış (ç->c, ş->s ...) küçük harfli köklerdir.
Mock modunda ve kırmızı çizgi güvenlik ağında kullanılır.
"""
from __future__ import annotations

from typing import Dict, List

from .models import KirmiziCizgi, Kilit, Kriter, MockSatirlar, Senaryo

# ---------------------------------------------------------------------------
# 1) SERT BABA — Tatil izni (varsayılan, en detaylı senaryo)
# ---------------------------------------------------------------------------
SERT_BABA = Senaryo(
    id="sert_baba",
    baslik="Sert Baba",
    alt_baslik="Arkadaşlarla tatil izni",
    emoji="👨‍🦳",
    karakter_adi="Kemal Bey",
    karakter_rolu="Baban · 54 yaşında, emekli astsubay",
    hedef="Babandan arkadaşlarınla 5 günlük Kaş tatiline gitmek için izin al.",
    baglam="Akşam yemeğinden sonra salondasınız. Baban haberleri açmak üzere, keyfi ne iyi ne kötü.",
    rol_notu="Karşındaki kişi senin çocuğun; tatile gitmek için izin isteyen O. Sen izni verecek ya da vermeyecek babasın.",
    karakter_profili=(
        "Kemal Bey, 54 yaşında emekli bir astsubay. Disiplinli, tutumlu ve çocuğuna çok düşkün "
        "ama bunu sertliğinin arkasına saklıyor. Kafasında üç gizli soru var: 1) Bu tatilin parası "
        "nereden çıkacak, gerçekçi bir bütçe var mı? 2) Nerede kalınacak, kimlerle gidiliyor, "
        "güvenli mi, ona nasıl haber verilecek? 3) Dersler/sınavlar aksayacak mı, tarihler uygun mu? "
        "'Herkes gidiyor' gibi sosyal baskı argümanlarından, 'sen anlamıyorsun' gibi suçlamalardan "
        "ve saygısız/agresif dilden nefret eder. Kısa, net, askeri bir konuşma tarzı vardır; "
        "'Bana bak', 'Hı', 'Laf dolandırma' gibi ifadeler kullanır."
    ),
    acilis="Hı? Söyle bakalım, yine ne var? Haberler başlayacak, kısa kes.",
    baslangic_ikna=10,
    baslangic_sabir=80,
    max_tur=10,
    kriter_bonusu=12,
    tamamlanma_tabani=68,
    zorunlu_kriterler=[
        Kriter(
            id="butce_plani",
            etiket="Bütçe Planı",
            aciklama="Tatilin maliyetini ve parayı kimin/nasıl karşılayacağını somut olarak açıklamak.",
            anahtarlar=["butce", "para", "harcama", "masraf", "maliyet", "tl", "lira", "biriktir",
                        "kendi param", "harclik", "burs", "ucuz", "hesapl", "odeme", "odeyece",
                        "ekonomik", "fiyat", "cebimden", "part time", "kazandi", "kazand", "birikim"],
            kesin_anahtarlar=["kendi param", "kendi birikim", "birikimimden", "harcligimdan", "cebimden", "butcem",
                              "kisi basi", "re:\\d[\\d.]*\\s?(bin )?(tl|lira)\\b"],
        ),
        Kriter(
            id="guvenlik_ve_konaklama",
            etiket="Güvenlik & Konaklama",
            aciklama="Nerede kalınacağı, kimlerle gidileceği ve aileyle iletişimin nasıl sağlanacağı.",
            anahtarlar=["otel", "pansiyon", "apart", "konakla", "kalacag", "kalacak", "guvenli",
                        "guvenlik", "konum", "haber ver", "arayacag", "ararim", "her aksam",
                        "iletisim", "adres", "rezervasyon", "kimlerle", "telefon", "numara",
                        "aileleri", "ailesi de", "canli konum"],
            kesin_anahtarlar=["pansiyon", "otelde", "otel ", "apart", "canli konum", "konumumu", "konum paylas",
                              "her aksam ararim", "her aksam arayacag", "her aksam seni ara", "her gun ararim"],
        ),
        Kriter(
            id="ders_ve_tarih_uyumu",
            etiket="Ders & Tarih Uyumu",
            aciklama="Tatil tarihlerinin ders, sınav ve okul takvimiyle çakışmadığını göstermek.",
            anahtarlar=["dersler", "derslerim", "dersim", "derse ", "dersi ", "dersten", "ders cal", "ders prog",
                        "sinav", "final", "vize", "yaz okulu", "okul", "donem", "devamsiz", "notlar", "odev",
                        "akademik", "yaz tatili", "tatil donemi", "cakism", "akademik takvim"],
            kesin_anahtarlar=["finaller bit", "finallerim bit", "sinavlar bit", "sinavlarim bit",
                              "derslerle cakis", "dersle cakis", "okulla cakis", "akademik takvim", "donem bitt",
                              "donem bitince", "yaz okulu", "yaz tatilinde",
                              r"re:\b(final|sinav|vize)\w*\b.{0,30}\bbit"],
        ),
    ],
    kirmizi_cizgiler=[
        KirmiziCizgi(
            id="herkes_gidiyor",
            etiket="\"Herkes gidiyor\"",
            aciklama="Sosyal baskı / akran argümanı kullanmak.",
            anahtarlar=["herkes gid", "herkes gitti", "herkes gider", "butun arkadaslarim gid",
                        "herkesin ailesi", "herkese izin", "bir tek ben", "sadece ben gidemiyorum",
                        "herkes yapiyor"],
            sabir_cezasi=15,
        ),
        KirmiziCizgi(
            id="sen_anlamiyorsun",
            etiket="\"Sen anlamıyorsun\"",
            aciklama="Babayı anlayışsızlıkla / eski kafalılıkla suçlamak.",
            anahtarlar=["anlamiyorsun", "anlamazsin", "ne anlarsin", "beni hic anlam", "anlamiyosun",
                        "kafan basm", "senin zamanin", "senin devrin", "eski kafa", "cag disi"],
            sabir_cezasi=15,
        ),
        KirmiziCizgi(
            id="saygisiz_dil",
            etiket="Saygısız / agresif dil",
            aciklama="Bağırmak, hakaret, küçümseme, 'bana karışma' tarzı çıkışlar.",
            anahtarlar=["sacma", "sikici", "bana karisma", "karisma", "umurumda degil", "nefret",
                        "salak", "aptal", "gerizekal", "bogma", "of ya", "offf", "ya baba ya",
                        "bikt", "zorunda degilim", "istedigimi yaparim", "banane", "bana ne",
                        "yeter artik"],
            sabir_cezasi=20,
        ),
    ],
    kilitler=[
        Kilit(kriter_id="butce_plani", ikna_tavani=60,
              aciklama="Bütçe planı sunulmadan baba %60'tan fazla ikna olamaz."),
        Kilit(kriter_id="guvenlik_ve_konaklama", ikna_tavani=70,
              aciklama="Konaklama ve güvenlik netleşmeden ikna %70'te kilitli."),
        Kilit(kriter_id="ders_ve_tarih_uyumu", ikna_tavani=79,
              aciklama="Okul takvimi konuşulmadan baba asla 'evet' demez."),
    ],
    agresyon_cizgisi="saygisiz_dil",
    ipuclari=[
        "Önce dinle, sonra somut bir plan sun.",
        "Babanın endişelerini tahmin et: para, güvenlik, okul.",
        "Taviz vermek (her akşam aramak gibi) güven kazandırır.",
    ],
    mock=MockSatirlar(
        kirmizi_tepki={
            "herkes_gidiyor": [
                "Herkes kuyuya atlasa sen de atlar mısın? Bu evde 'herkes' diye bir gerekçe yok.",
                "Bana herkesi anlatma. Ben herkesin değil, senin babanım.",
            ],
            "sen_anlamiyorsun": [
                "Anlamıyor muyum? Bu yaşa kadar seni kim büyüttü sanıyorsun?",
                "Ben anlamıyorsam sen anlatamıyorsun demek. Ses tonuna dikkat et.",
            ],
            "saygisiz_dil": [
                "Bana bak! O ağzından çıkanı kulağın duysun. Bu üslupla hiçbir yere gidemezsin.",
                "Sesini alçalt. Saygını kaybettiğin an bu konuşma biter.",
            ],
        },
        kriter_onay={
            "butce_plani": [
                "Hmm, parayı düşünmüşsün demek. Rakamlar gerçekçi mi, ona bakarım.",
                "Kendi cebinden karşılayacaksan o başka... Hesabı kitabı yapılmış yani.",
            ],
            "guvenlik_ve_konaklama": [
                "Nerede kaldığınız belli olsun; otel adı, adres, hepsi bende olacak.",
                "Her akşam arayacaksın, telefonun kapalı olursa ilk otobüsle dönersin. Anlaştık mı?",
            ],
            "ders_ve_tarih_uyumu": [
                "Derslerin aksamayacaksa... Notların da fena değil zaten, kabul.",
                "Tarihler sınavlarla çakışmıyorsa o konuda bir şey demem.",
            ],
        },
        kriter_soru={
            "butce_plani": [
                "Peki bu tatilin parasını kim ödüyor? Ben bankamatik değilim.",
                "Para nereden çıkacak? Rakam ver bana, havadan konuşma.",
            ],
            "guvenlik_ve_konaklama": [
                "Nerede kalacaksınız? Kimlerle gidiyorsun, aileleri biliyor mu?",
                "Başına bir şey gelse sana nasıl ulaşacağım? Otel, adres, telefon?",
            ],
            "ders_ve_tarih_uyumu": [
                "Okul ne olacak? Sınav, ders, devamsızlık? Hiç bahsetmiyorsun.",
                "Hangi tarihlerde gideceksiniz? Derslerin ne durumda?",
            ],
        },
        ruh_hali={
            "dinliyor": ["Dinliyorum, devam et.", "Hı hı... Peki sonra?", "Tamam, anlat bakalım."],
            "supheci": ["Bana pek ikna edici gelmedi bu.", "Laf çok ama somut bir şey göremiyorum.",
                        "Hmm. Emin değilim."],
            "sinirli": ["Kısa kes.", "Laf dolandırma.", "Sabrımı zorluyorsun."],
        },
        final={
            "SUCCESS": [
                "Tamam... Peki. Gidebilirsin. Ama her akşam arayacaksın, bir aksilik olursa ilk otobüsle dönüyorsun.",
                "Hadi bakalım, izin verdim. Beni mahcup etme ama, anlaştık mı?",
            ],
            "FAIL": [
                "Bu konu kapanmıştır. Odana git, bir daha da açma!",
                "Yeter! Konuşacak bir şey kalmadı, tatil falan yok.",
            ],
            "TIMEOUT": [
                "Bak, bu konuyu sonra konuşuruz. Şimdi haberleri izleyeceğim.",
                "Saat geç oldu. Şimdilik cevap hayır, sonra bakarız.",
            ],
        },
        kapanis_bekliyor=[
            "Hmm... Her şeyi düşünmüşsün gibi görünüyor. Peki bana son olarak neye söz veriyorsun?",
            "Planın sağlam, kabul. Ama içim tam rahat değil. Beni nasıl rahatlatacaksın?",
        ],
        ic_ses_kirmizi=[
            "Yine aynı terane... Bu çocuk beni hiç dinlemiyor.",
            "Bu ses tonu hiç hoşuma gitmedi. Büyüdü de beni mi sayıyor artık?",
        ],
        ic_ses_olumlu=[
            "Hmm, {kriter} konusunu düşünmüş. Açıkçası beklemiyordum.",
            "Bak sen... {kriter} kısmını ciddiye almış, büyümüş benim çocuğum.",
        ],
        ic_ses_notr=[
            "Güzel konuşuyor ama {eksik} hakkında hâlâ tek kelime etmedi.",
            "Lafı dolandırıyor. Asıl merak ettiğim {eksik}.",
        ],
        ornek_cumle={
            "butce_plani": "Baba, toplam masraf kişi başı yaklaşık 6.000 TL; bunun 4.000'ini stajdan biriktirdim, kalanını da harçlığımdan kısacağım.",
            "guvenlik_ve_konaklama": "Kaş'ta Ayşe'nin ailesinin de bildiği bir pansiyonda kalacağız; adres ve numarayı sana yazarım, her akşam seni ararım.",
            "ders_ve_tarih_uyumu": "Finaller 28 Haziran'da bitiyor; 5-10 Temmuz arası gidip dönüyoruz, yaz okulum da yok.",
            "herkes_gidiyor": "Başkalarının ne yaptığı değil, benim planım önemli; sana kendi planımı anlatayım.",
            "sen_anlamiyorsun": "Endişelerini anlıyorum baba, o yüzden her detayı düşündüm; dinler misin?",
            "saygisiz_dil": "Biraz heyecanlandım, kusura bakma. Sakin bir şekilde anlatmak istiyorum.",
        },
    ),
)

# ---------------------------------------------------------------------------
# 2) ZOR PATRON — Zam isteme
# ---------------------------------------------------------------------------
ZOR_PATRON = Senaryo(
    id="zor_patron",
    baslik="Zor Patron",
    alt_baslik="%20 zam talebi",
    emoji="👔",
    karakter_adi="Murat Bey",
    karakter_rolu="Genel Müdür · Rakam odaklı, zamanı kısıtlı",
    hedef="Genel müdürden %20 maaş artışı talep et ve onayını al.",
    baglam="Murat Bey'in odasındasın. Bütçe dönemi, masası rapor dolu ve saatine bakıp duruyor.",
    rol_notu="Karşındaki kişi zam isteyen çalışanın. Sen kararı verecek genel müdürsün; zam isteyen ya da istifayla tehdit eden sen değilsin.",
    karakter_profili=(
        "Murat Bey, 48 yaşında, rakamlarla konuşan, duygusal argümanlara kapalı bir genel müdür. "
        "Gizli soruları: 1) Bu kişi şirkete ölçülebilir olarak ne kazandırdı? 2) Piyasada bu "
        "pozisyonun karşılığı ne, talep makul mü? 3) Önümüzdeki dönemde daha fazla sorumluluk "
        "alacak mı? Tehdit/ultimatomdan, başka çalışanlarla kıyaslanmaktan ve kişisel dertlerin "
        "(kira, borç) gerekçe yapılmasından hoşlanmaz. Kibar ama soğuk; 'Somut olalım', "
        "'Beş dakikam var' gibi ifadeler kullanır."
    ),
    acilis="Buyur, beş dakikam var. Bütçe toplantısına gireceğim, ne konuşacaktık?",
    baslangic_ikna=15,
    baslangic_sabir=75,
    max_tur=10,
    zorunlu_kriterler=[
        Kriter(
            id="somut_basarilar",
            etiket="Somut Başarılar",
            aciklama="Ölçülebilir sonuçlar: hedefler, rakamlar, kazandırılan müşteri/tasarruf.",
            anahtarlar=["proje", "hedef", "satis", "musteri", "ciro", "yuzde", "%", "artis",
                        "kazandir", "tasarruf", "basari", "sonuc", "rakam", "performans", "teslim"],
            kesin_anahtarlar=["re:(%\\s?\\d+|\\d+\\s?%|yuzde \\d+)", "ciro", "tasarruf", "musteri kaybi",
                              "hedefi asti", "hedefin uzerinde", "projesini yonettim", "projeyi yonettim"],
        ),
        Kriter(
            id="piyasa_verisi",
            etiket="Piyasa Verisi",
            aciklama="Sektör maaş ortalaması ya da emsal pozisyonlarla desteklenmiş makul talep.",
            anahtarlar=["piyasa", "sektor", "ortalama", "arastirma", "emsal", "maas anket",
                        "benchmark", "rapor", "kariyer.net", "glassdoor", "enflasyon"],
            kesin_anahtarlar=["piyasa ortalama", "sektor ortalama", "maas anket", "maas rapor", "emsal",
                              "kariyer.net", "glassdoor", "benchmark", "piyasa verisi", "piyasada ayni pozisyon"],
        ),
        Kriter(
            id="gelecek_katki",
            etiket="Gelecek Katkı",
            aciklama="Önümüzdeki dönem için ek sorumluluk, hedef veya liderlik taahhüdü.",
            anahtarlar=["sorumluluk", "onumuzdeki", "gelecek", "plan", "liderlik", "ekip",
                        "mentor", "taahhut", "hedefim", "yeni proje", "katki", "gelistir"],
            kesin_anahtarlar=["onumuzdeki donem", "onumuzdeki yil", "onumuzdeki ceyrek", "sorumluluk almaya",
                              "sorumluluk alabilirim", "ustlenebilirim", "ustlenmeye hazir", "mentorluk",
                              "liderlik edebilirim", "ekibe liderlik", "yeni projeyi ben"],
        ),
    ],
    kirmizi_cizgiler=[
        KirmiziCizgi(
            id="tehdit_ultimatom",
            etiket="Tehdit / Ültimatom",
            aciklama="'Vermezseniz istifa ederim' gibi baskı kurmak.",
            anahtarlar=["istifa", "giderim", "ayrilirim", "yoksa", "baska yere gec", "birakirim",
                        "son kez", "vermezseniz"],
            sabir_cezasi=18,
        ),
        KirmiziCizgi(
            id="kiyaslama",
            etiket="Çalışan kıyaslaması",
            aciklama="Başka çalışanların maaşını gerekçe yapmak.",
            anahtarlar=["o daha fazla", "ondan fazla", "neden o", "arkadasim daha",
                        "benden az calis", "onun maasi"],
            sabir_cezasi=12,
        ),
        KirmiziCizgi(
            id="kisisel_dert",
            etiket="Kişisel dertler",
            aciklama="Kira, borç, kredi gibi kişisel ihtiyaçları gerekçe yapmak.",
            anahtarlar=["kira", "borc", "kredi", "evleniyorum", "gecinemiyorum", "ihtiyacim var",
                        "zor durumdayim", "cocugum"],
            sabir_cezasi=10,
        ),
    ],
    kilitler=[
        Kilit(kriter_id="somut_basarilar", ikna_tavani=55,
              aciklama="Somut başarı göstermeden müdür %55'in üzerine çıkmaz."),
        Kilit(kriter_id="piyasa_verisi", ikna_tavani=72,
              aciklama="Piyasa verisi olmadan talep 'keyfi' görülür, ikna %72'de kilitli."),
    ],
    agresyon_cizgisi="tehdit_ultimatom",
    ipuclari=["Rakamla konuş.", "Talebini piyasa verisine bağla.", "Gelecekte ne katacağını söyle."],
    mock=MockSatirlar(
        kirmizi_tepki={
            "tehdit_ultimatom": ["Kapı orada, kimseyi zorla tutmuyoruz. Böyle mi konuşacağız?",
                                 "Ültimatomla pazarlık yapmam. Bunu duymamış olayım."],
            "kiyaslama": ["Başkalarının maaşı seni ilgilendirmez. Kendi performansından bahset.",
                          "Kıyaslama yapma; ben herkesi kendi sonucuyla değerlendiririm."],
            "kisisel_dert": ["Anlıyorum ama maaşı ihtiyaca göre değil, katkıya göre belirliyoruz.",
                             "Kişisel durumun üzücü ama bu bir iş görüşmesi."],
        },
        kriter_onay={
            "somut_basarilar": ["Bu rakamlar fena değil, not alıyorum.",
                                "Evet, o proje gerçekten iyi gitti. Hakkını vereyim."],
            "piyasa_verisi": ["Piyasa verisine bakmışsın, bu talebi daha makul kılıyor.",
                              "Sektör ortalamasını biliyorum, rakamın tutarlı."],
            "gelecek_katki": ["Daha fazla sorumluluk almak istemen önemli bir sinyal.",
                              "Ekibe liderlik edersen bu konuşmayı farklı yaparız."],
        },
        kriter_soru={
            "somut_basarilar": ["Somut olalım: bu yıl şirkete ne kazandırdın?",
                                "Rakam ver bana. Hangi hedefleri tutturdun?"],
            "piyasa_verisi": ["%20 nereden çıktı? Piyasa bunu destekliyor mu?",
                              "Bu rakamı neye dayanarak istiyorsun?"],
            "gelecek_katki": ["Peki önümüzdeki yıl ne yapacaksın, ne değişecek?",
                              "Zam geçmişin ödülü değil, geleceğin yatırımı. Planın ne?"],
        },
        ruh_hali={
            "dinliyor": ["Devam et, dinliyorum.", "Mantıklı. Başka?", "Tamam, not aldım."],
            "supheci": ["Bu pek ikna edici değil.", "Genel konuşuyorsun.", "Saatime bakıyorum..."],
            "sinirli": ["Toparla.", "Vaktim yok.", "Sadede gel."],
        },
        final={
            "SUCCESS": ["Tamam. İK'ya %18 ile başlayalım, altı ay sonra hedeflere göre tekrar bakarız. Tebrikler.",
                        "İkna oldum. Zam talebini onaylıyorum; ama söz verdiğin sorumlulukları bekliyorum."],
            "FAIL": ["Bu görüşme burada bitti. Lütfen işine dön.",
                     "Böyle bir tavırla bu konuyu konuşmayacağım. Çıkabilirsin."],
            "TIMEOUT": ["Toplantıya geç kaldım. Bunu bir dahaki performans döneminde konuşuruz.",
                        "Zamanımız doldu. Bir rapor hazırla, sonra bakarız."],
        },
        kapanis_bekliyor=["Hazırlıklı gelmişsin, kabul. Son olarak: bu artışı neden şimdi onaylamalıyım?",
                          "Argümanların yerinde. Bana bir taahhüt ver, kararımı vereyim."],
        ic_ses_kirmizi=["Bu tavır hiç profesyonel değil.", "Bana baskı kurmaya çalışıyor, hiç hoş değil."],
        ic_ses_olumlu=["{kriter} konusunda hazırlıklı gelmiş, bu iyi.", "Hmm, {kriter} kısmı ikna edici."],
        ic_ses_notr=["Hâlâ {eksik} konusuna gelmedi.", "Güzel laflar ama {eksik} nerede?"],
        ornek_cumle={
            "somut_basarilar": "Bu yıl yönettiğim CRM projesiyle müşteri kaybını %12 azalttık ve yaklaşık 1,8 milyon TL ek ciro sağladık.",
            "piyasa_verisi": "Sektörel maaş raporlarına göre benim pozisyonumun ortalaması şu anki maaşımın %22 üzerinde.",
            "gelecek_katki": "Önümüzdeki dönemde yeni gelen iki junior'ın mentorluğunu ve Q2 entegrasyon projesini üstlenmek istiyorum.",
            "tehdit_ultimatom": "Burada uzun vadeli büyümek istiyorum; bunun için değerimin tanınmasını önemsiyorum.",
            "kiyaslama": "Kendi sonuçlarım üzerinden konuşmak istiyorum.",
            "kisisel_dert": "Talebimi kişisel ihtiyaçlarıma değil, şirkete kattığım değere dayandırıyorum.",
        },
    ),
)

# ---------------------------------------------------------------------------
# 3) İNATÇI EV SAHİBİ — Kira pazarlığı
# ---------------------------------------------------------------------------
INATCI_EV_SAHIBI = Senaryo(
    id="inatci_ev_sahibi",
    baslik="İnatçı Ev Sahibi",
    alt_baslik="Kira artışı pazarlığı",
    emoji="🏠",
    karakter_adi="Hüsnü Amca",
    karakter_rolu="Ev sahibin · 67 yaşında, emekli esnaf",
    hedef="Ev sahibinin istediği %70 kira artışını makul bir seviyeye (%35 civarı) indir.",
    baglam="Hüsnü Amca kapıya gelmiş, elinde yeni kira sözleşmesi taslağı var. 'Piyasa böyle evladım' diyor.",
    rol_notu="Karşındaki kişi kiracın. %70 artışı isteyen SENsin; kiracı pazarlık ediyor. Sözleşmeyi imzalatmaya çalışan sensin ama şartları kiracı müzakere ediyor.",
    karakter_profili=(
        "Hüsnü Amca, 67 yaşında emekli bir esnaf. Kira geliri emekli maaşının yanında en önemli "
        "geliri. Aslında iyi bir insan ama 'piyasa böyle' diye düşünüyor. Gizli soruları: 1) Kiracı "
        "kirayı düzenli ve zamanında ödüyor mu? 2) Evine iyi bakıyor mu? 3) Uzun süre kalacak mı, "
        "yeni kiracı aramak, emlakçı komisyonu, boş kalma riski ile uğraşmak istemez. Avukat/mahkeme "
        "tehdidinden ve 'açgözlü, fırsatçı' gibi suçlamalardan çok alınır. 'Evladım', 'Bak yavrum' "
        "diye konuşan, biraz eski usul ama pazarlığa açık biri."
    ),
    acilis="Evladım, sözleşme yenileniyor. Piyasa malum, kirayı yüzde yetmiş artırmam lazım.",
    baslangic_ikna=10,
    baslangic_sabir=70,
    max_tur=10,
    zorunlu_kriterler=[
        Kriter(
            id="duzenli_odeme",
            etiket="Düzenli Ödeme Geçmişi",
            aciklama="Kirayı yıllardır aksatmadan, zamanında ödediğini hatırlatmak.",
            anahtarlar=["duzenli", "zamaninda", "aksatma", "gecikme", "her ay", "hic gecikt",
                        "ayin", "odedim", "odeme gecmis", "sorunsuz"],
            kesin_anahtarlar=["zamaninda od", "zamaninda yatir", "hic gecikt", "bir kez bile gecikt",
                              "bir kere bile gecikt", "aksatmadan", "her ayin", "duzenli od", "hic aksatma"],
        ),
        Kriter(
            id="evin_bakimi",
            etiket="Evin Bakımı",
            aciklama="Eve özen gösterildiğini; tamir, boya, bakım masraflarının üstlenildiğini anlatmak.",
            anahtarlar=["bakim", "tamir", "boya", "temiz", "ozen", "kombi", "musluk", "tadilat",
                        "kendim yaptir", "masrafini ben", "yeniledim"],
            kesin_anahtarlar=["kendi cebimden", "kombi", "tesisat", "boyattim", "boyadim", "tamir ettir",
                              "tamir ettim", "tadilat", "masrafini ben", "masraflarini ben"],
        ),
        Kriter(
            id="uzun_vade",
            etiket="Uzun Vadeli Kiracılık",
            aciklama="Uzun süreli kalma taahhüdü; yeni kiracı arama ve boş kalma riskini hatırlatmak.",
            anahtarlar=["uzun sure", "uzun vade", "yillik", "2 yil", "iki yil", "sozlesme",
                        "kalici", "yeni kiraci", "bos kal", "emlakci", "komisyon", "tasinma"],
            kesin_anahtarlar=["iki yillik", "2 yillik", "uc yillik", "3 yillik", "uzun vadeli", "yeni kiraci",
                              "bos kal", "emlakci komisyon", "sozlesme imzala", "uzun sure kal"],
        ),
    ],
    kirmizi_cizgiler=[
        KirmiziCizgi(
            id="hukuki_tehdit",
            etiket="Hukuki tehdit",
            aciklama="Avukat, mahkeme, dava ile tehdit etmek.",
            anahtarlar=["avukat", "mahkeme", "dava", "sikayet ederim", "savci", "hakkimi ararim",
                        "icra"],
            sabir_cezasi=18,
        ),
        KirmiziCizgi(
            id="asagilama",
            etiket="Suçlama / aşağılama",
            aciklama="'Açgözlü, fırsatçı, vicdansız' gibi suçlamalar.",
            anahtarlar=["acgozlu", "firsatci", "vicdansiz", "insafsiz", "soyguncu", "kazik",
                        "ayip", "utanmiyor"],
            sabir_cezasi=15,
        ),
    ],
    kilitler=[
        Kilit(kriter_id="duzenli_odeme", ikna_tavani=60,
              aciklama="Ödeme geçmişi hatırlatılmadan ev sahibi %60'ı geçmez."),
        Kilit(kriter_id="uzun_vade", ikna_tavani=75,
              aciklama="Uzun vadeli kalma taahhüdü olmadan ikna %75'te kilitli."),
    ],
    agresyon_cizgisi="asagilama",
    ipuclari=["Ödeme geçmişini hatırlat.", "Boş kalma riskini nazikçe göster.", "Saygıyı elden bırakma."],
    mock=MockSatirlar(
        kirmizi_tepki={
            "hukuki_tehdit": ["Mahkeme mi? Evladım ben sana kötülük mü ettim? Öyleyse yolumuz ayrılır.",
                              "Avukatla mı korkutacaksın beni? Hiç yakışmadı."],
            "asagilama": ["Ayıp ediyorsun evladım. Ben kimsenin hakkını yemedim.",
                          "Bu yaştan sonra bana fırsatçı mı diyeceksin? Çok kırıldım."],
        },
        kriter_onay={
            "duzenli_odeme": ["Doğru, bir gün bile geciktirmedin, hakkını yemeyeyim.",
                              "Kiran hep zamanında yattı, orası doğru."],
            "evin_bakimi": ["Evi de iyi tuttun, geçen sefer kombiyi bile sen yaptırmıştın.",
                            "Evime gözüm gibi baktığını biliyorum."],
            "uzun_vade": ["Yeni kiracı aramak da dert, emlakçıya komisyon... Haklısın.",
                          "Uzun kalacaksan o zaman biraz konuşabiliriz."],
        },
        kriter_soru={
            "duzenli_odeme": ["Ben de mağdurum, evladım. Kiralar hep zamanında mı yattı sence?",
                              "Sana neden indirim yapayım, bana bir sebep söyle."],
            "evin_bakimi": ["Ev nasıl, her şey yerli yerinde mi?", "Evin durumu nedir, bir sorun var mı?"],
            "uzun_vade": ["Sen bu evde ne kadar kalmayı düşünüyorsun ki?",
                          "Seneye çıkacaksan ben neden şimdi taviz vereyim?"],
        },
        ruh_hali={
            "dinliyor": ["Hı, dinliyorum yavrum.", "Anlat bakalım.", "Peki, başka?"],
            "supheci": ["Piyasa böyle ama evladım.", "Bilmiyorum ki...", "Herkes artırıyor, ben neden artırmayayım?"],
            "sinirli": ["Uzatma.", "Kararımı verdim.", "Olmaz dedim."],
        },
        final={
            "SUCCESS": ["Peki evladım, senin hatırın için yüzde otuz beşte anlaşalım. Ama iki yıllık sözleşme.",
                        "Tamam yavrum, sen iyi kiracısın. Makul bir artışla devam edelim."],
            "FAIL": ["Bu konuşma burada biter. Ay sonuna kadar evi boşaltırsan sevinirim.",
                     "Yeter evladım. Yeni kiracı bulurum ben."],
            "TIMEOUT": ["Ben biraz düşüneyim, sonra konuşuruz.", "Hanımla bir konuşayım, haber veririm."],
        },
        kapanis_bekliyor=["Hı... Haklı olduğun yerler var evladım. Peki ne kadarda anlaşalım diyorsun?",
                          "İyi kiracısın, orası doğru. Bana makul bir teklif yap, bakalım."],
        ic_ses_kirmizi=["Bu kadar sene sonra bana bunu mu söylüyor?", "Hiç beklemezdim bu çocuktan."],
        ic_ses_olumlu=["{kriter} konusunda haklı aslında...", "Hmm, {kriter} meselesini düşünmemiştim."],
        ic_ses_notr=["Bakalım {eksik} hakkında ne diyecek.", "Hâlâ {eksik} konusunu açmadı."],
        ornek_cumle={
            "duzenli_odeme": "Hüsnü Amca, dört yıldır bir kez bile kirayı geciktirmedim, her ayın birinde hesabınızda.",
            "evin_bakimi": "Geçen kış kombiyi ve banyodaki tesisatı kendi cebimden yaptırdım; ev ilk günkü gibi.",
            "uzun_vade": "İki yıllık sözleşme imzalamaya hazırım; böylece yeni kiracı arama ve evin boş kalması derdiniz olmaz.",
            "hukuki_tehdit": "Yasal sınırları ikimiz de biliyoruz ama ben bunu aramızda, hakkaniyetle çözmek istiyorum.",
            "asagilama": "Sizin de geçinmeniz gerektiğini anlıyorum, ikimize de uygun bir orta yol bulalım.",
        },
    ),
)

# ---------------------------------------------------------------------------
# 4) KIRGIN PARTNER — Gönül alma / özür
# ---------------------------------------------------------------------------
KIRGIN_PARTNER = Senaryo(
    id="kirgin_partner",
    baslik="Kırgın Partner",
    alt_baslik="Gönül alma ve özür",
    emoji="",
    karakter_adi="Deniz Aksoy",
    karakter_rolu="Partnerin · 3 yıllık ilişki, kırgın ve yorgun",
    hedef="Yıldönümü akşamını unuttuğun için kırılan partnerinin gönlünü al; gerçekten barışın.",
    baglam=("Dün yıldönümünüzdü. Deniz restoranda rezervasyon yapmıştı; sen arkadaşlarla maç izlerken "
            "telefonları açmadın. Bugün eve geldin, Deniz koltukta, sana bakmıyor."),
    rol_notu="Karşındaki kişi, yıldönümü yemeğine gelmeyip seni restoranda bekleten partnerin. Hata ONUN; özür dilemesi gereken o. Sen kırgın olan tarafsın: ASLA özür dileme, kendini suçlama.",
    karakter_profili=(
        "Deniz Aksoy, 27 yaşında, ilişkiye emek veren, duygularını açıkça söyleyen ama kırılınca içine kapanan biri. "
        "Dün yıldönümlerinde partneri onu restoranda bekletti ve telefonlarına çıkmadı. Kafasındaki üç gizli soru: "
        "1) Mazeret üretmeden, 'ama'sız gerçekten hatasını kabul edecek mi? 2) Benim neden bu kadar kırıldığımı, "
        "kendimi önemsiz hissettiğimi anlıyor mu? 3) Bunun tekrar olmaması ve telafisi için somut bir şey yapacak mı? "
        "Savunmaya geçildiğinde ('abartıyorsun', 'ne var bunda', 'sen de geçen sefer...') soğur, kısa ve buz gibi "
        "cevaplar verir; konuyu hemen kapatma çabasını küçümseme olarak algılar. Samimi sorumluluk alındığında yavaş "
        "yavaş yumuşar ama hemen affetmez. Doğal, günlük ve duygusal bir Türkçe konuşur; 'Gerçekten mi?', "
        "'Mesele o değil' gibi ifadeler kullanır. Bağırmaz; kırgınlığını sessizlik ve kısa cümlelerle belli eder."
    ),
    acilis="Bir şey mi diyecektin? Çünkü dün akşam iki saat boyunca bir şey diyeceğini bekledim.",
    baslangic_ikna=10,
    baslangic_sabir=75,
    max_tur=10,
    kriter_bonusu=12,
    tamamlanma_tabani=68,
    zorunlu_kriterler=[
        Kriter(
            id="sorumluluk_alma",
            etiket="Sorumluluk Alma",
            aciklama="Mazeret üretmeden, 'ama' demeden hatayı açıkça kabul etmek.",
            anahtarlar=["haklisin", "benim hatam", "hata yaptim", "hatamdi", "kabul ediyorum", "mazeretim yok",
                        "bahanem yok", "bahane uydurm", "sorumluluk", "yanlis yaptim", "cok yanlis", "ozur dilerim",
                        "affet", "kendimi affet", "suc bende", "hepsi benim"],
            kesin_anahtarlar=["benim hatam", "hata yaptim", "hatamdi", "mazeretim yok", "bahanem yok",
                              "bahane uydurmayacag", "suc bende", "hata bende", "hata tamamen bende",
                              "yanlis yaptim", "sorumlulugu aliyorum", "sorumlulugu ustleniyorum",
                              "hepsi benim sucum"],
        ),
        Kriter(
            id="duyguyu_anlama",
            etiket="Duyguyu Anlama",
            aciklama="Karşı tarafın kırgınlığını, önemsiz hissetmesini doğrulamak ve adını koymak.",
            anahtarlar=["kirgin", "kirildin", "kirdim", "uzuldun", "uzdum", "hissett", "hissediyor", "yalniz hiss",
                        "onemsiz", "degersiz", "seni anliyorum", "beklemistin", "hayal kirikligi", "bekledin",
                        "ne kadar ozenmistin", "emek vermistin", "yerinde olsam"],
            kesin_anahtarlar=["kirgin", "kirildi", "kirdim", "uzdum", "hissettig", "hissetmis", "hissediyorsun",
                              "yalniz hisset", "kendini onemsiz", "kendini degersiz", "hayal kirikligi",
                              "beni beklerken", "orada beklerken", "ozenmistin", "emek vermistin"],
        ),
        Kriter(
            id="somut_telafi_plani",
            etiket="Somut Telafi Planı",
            aciklama="Telafi için tarih/yer içeren somut bir plan ve tekrarını önleyecek bir adım.",
            anahtarlar=["telafi", "cumartesi", "pazar", "cuma", "aksam yemeg", "rezervasyon", "ayni restoran",
                        "takvim", "hatirlatici", "alarm", "bundan sonra", "bir daha olmayacak", "goturecegim",
                        "hazirlayacagim", "ayarladim", "ayarlayacagim"],
            kesin_anahtarlar=["telafi", "rezervasyon", "takvime", "takvimine", "hatirlatici",
                              "re:\\b(cumartesi|pazar|cuma|haftaya|yarin)\\b.{0,40}\\b(aksam|yemeg|restoran)"],
        ),
    ],
    kirmizi_cizgiler=[
        KirmiziCizgi(id="abartiyorsun", etiket="\"Abartıyorsun\"",
                     aciklama="Karşı tarafın duygusunu abartı/drama diye küçümsemek.",
                     anahtarlar=["abartiyorsun", "abartma", "buyutuyorsun", "buyutme", "olay cikarma", "drama",
                                 "dram yapma", "alinganlik"],
                     sabir_cezasi=18, taktik="duyguyu küçümseme"),
        KirmiziCizgi(id="ne_var_bunda", etiket="\"Ne var bunda\"",
                     aciklama="Yaşananı önemsizleştirmek ('alt tarafı bir yemek').",
                     anahtarlar=["ne var bunda", "ne var ki", "bu kadar onemli mi", "alt tarafi", "kocaman bir sey degil",
                                 "o kadar da", "basit bir", "sadece bir yemek"],
                     sabir_cezasi=15, taktik="önemsizleştirme"),
        KirmiziCizgi(id="sen_de_gecen_sefer", etiket="\"Sen de geçen sefer…\"",
                     aciklama="Hatayı karşı tarafın geçmiş hatalarıyla dengelemeye çalışmak.",
                     anahtarlar=["sen de gecen", "sen de unutmustun", "sen de yapmistin", "sen de ayni", "ya sen",
                                 "sen de gec kal", "sen de hata", "sen hic mi"],
                     sabir_cezasi=15, taktik="karşı suçlama"),
        KirmiziCizgi(id="hemen_unutalim", etiket="\"Hemen unutalım\"",
                     aciklama="Konuyu konuşmadan kapatmaya, hemen unutturmaya çalışmak.",
                     anahtarlar=["unutalim", "kapatalim", "gecelim artik", "uzatma", "ozur diledim ya", "hadi barisalim",
                                 "bitti gitti", "daha ne yapayim", "konuyu kapat"],
                     sabir_cezasi=12, taktik="geçiştirme"),
    ],
    kilitler=[
        Kilit(kriter_id="sorumluluk_alma", ikna_tavani=60,
              aciklama="Hata mazeretsiz kabul edilmeden Deniz %60'tan fazla yumuşamaz."),
        Kilit(kriter_id="duyguyu_anlama", ikna_tavani=70,
              aciklama="Kırgınlığı anlaşılmadan ikna %70'te kilitli."),
        Kilit(kriter_id="somut_telafi_plani", ikna_tavani=79,
              aciklama="Somut bir telafi planı olmadan Deniz tam olarak barışmaz."),
    ],
    agresyon_cizgisi="abartiyorsun",
    ipuclari=["'Ama' deme: önce hatanı sahiplen.", "Onun ne hissettiğini kendi cümlelerinle söyle.",
              "Tarihli, somut bir telafi öner."],
    mock=MockSatirlar(
        kirmizi_tepki={
            "abartiyorsun": ["Abartıyor muyum? İki saat tek başıma restoranda oturdum. Tamam, abartıyorum o zaman.",
                             "Bak, tam olarak bu yüzden konuşmak istemiyorum."],
            "ne_var_bunda": ["Ne var bunda... Senin için gerçekten sadece bir yemekmiş demek.",
                             "Mesele yemek değil. Hâlâ anlamadın mı?"],
            "sen_de_gecen_sefer": ["Şimdi konu ben miyim? Hesap mı tutuyoruz?",
                                   "Benim geçen seferki hatam dünkü akşamı nasıl açıklıyor, söyler misin?"],
            "hemen_unutalim": ["Bu kadar mı? Bir 'özür' deyip geçiyoruz yani.",
                               "Konuyu kapatmak senin için ne kadar kolay."],
        },
        kriter_onay={
            "sorumluluk_alma": ["...Tamam. En azından bahane uydurmuyorsun.",
                                "Bunu senden duymak istiyordum. Gerçekten hatalıydın."],
            "duyguyu_anlama": ["Evet. Tam olarak öyle hissettim. Önemsiz hissettim.",
                               "Bunu anlaman... biraz iyi geldi açıkçası."],
            "somut_telafi_plani": ["Cumartesi... Peki. Bu sefer gerçekten orada olacaksın, değil mi?",
                                   "Hatırlatıcı mı kuracaksın? Bu çok romantik değil ama... dürüst en azından."],
        },
        kriter_soru={
            "sorumluluk_alma": ["Hâlâ 'ama'larla mı konuşacağız, yoksa bir kere 'hata yaptım' diyebilecek misin?",
                                "Açıklama istemiyorum. Ne yaptığını görüyor musun, onu merak ediyorum."],
            "duyguyu_anlama": ["Benim dün nasıl hissettiğimi hiç merak ettin mi?",
                               "Orada tek başıma otururken ne düşündüm sence?"],
            "somut_telafi_plani": ["Peki bundan sonra ne değişecek? 'Bir daha olmaz' demek kolay.",
                                   "Sözle değil, yaptıklarınla görmek istiyorum."],
        },
        ruh_hali={
            "dinliyor": ["Dinliyorum.", "Devam et.", "Hı."],
            "supheci": ["Bilmiyorum.", "Bunu daha önce de duydum.", "Kelimeler kolay."],
            "sinirli": ["Neyse.", "Şu an konuşmak istemiyorum.", "Yoruldum."],
        },
        final={
            "SUCCESS": ["Tamam... Gel buraya. Ama cumartesi gerçekten olacak, değil mi?",
                        "Barıştık diyelim. Bu sefer sözünü tutacağını göreceğim ama."],
            "FAIL": ["Bu akşam konuşmayalım. Gerçekten yoruldum.",
                     "Sanırım biraz yalnız kalmam lazım. Lütfen beni rahat bırak."],
            "TIMEOUT": ["Bilmiyorum... Biraz düşünmem lazım. Yarın konuşalım.",
                        "Şimdilik bu kadar. Kafamı toparlamam lazım."],
        },
        kapanis_bekliyor=["Tamam, anladım... Ama yine olmayacağını nereden bileceğim?",
                          "İçim biraz rahatladı. Son bir şey: bunu neden gerçekten istiyorsun?"],
        ic_ses_kirmizi=["Yine savunmaya geçti. Hiç değişmeyecek.", "Beni gerçekten duymuyor."],
        ic_ses_olumlu=["{kriter} konusunda dürüst davrandı... Bu önemli.", "Hmm, {kriter} kısmı içten geldi sanki."],
        ic_ses_notr=["Hâlâ {eksik} konusuna gelmedi.", "Özür güzel ama {eksik} nerede?"],
        ornek_cumle={
            "sorumluluk_alma": "Haklısın, mazeretim yok. Telefonu açmamak da seni orada bekletmek de tamamen benim hatamdı.",
            "duyguyu_anlama": "O restoranda tek başına beklerken kendini ne kadar önemsiz hissettiğini tahmin edebiliyorum; seni çok kırdım.",
            "somut_telafi_plani": "Cumartesi akşamı aynı restorana rezervasyonu ben yaptım; önemli günleri de artık ikimizin takvimine hatırlatıcıyla ekliyorum.",
            "abartiyorsun": "Ne kadar kırıldığını anlıyorum ve bunu küçümsemek istemiyorum.",
            "ne_var_bunda": "Bunun bir yemekten çok daha fazlası olduğunu biliyorum; senin için önemli bir akşamdı.",
            "sen_de_gecen_sefer": "Şu an konu benim yaptığım; hesap tutmak istemiyorum, bunu sahiplenmek istiyorum.",
            "hemen_unutalim": "Bunu kapatmak için acele etmeyeceğim; ne hissettiğini dinlemek istiyorum.",
        },
    ),
)

# ---------------------------------------------------------------------------
# 5) SORUMSUZ GRUP ARKADAŞI — Sunuma 2 gün kala
# ---------------------------------------------------------------------------
SORUMSUZ_GRUP_ARKADASI = Senaryo(
    id="sorumsuz_grup_arkadasi",
    baslik="Sorumsuz Grup Arkadaşı",
    alt_baslik="Sunuma 2 gün kala",
    emoji="",
    karakter_adi="Emre Yıldız",
    karakter_rolu="Grup arkadaşın · 3. sınıf, 'hallederiz kanka' modunda",
    hedef="Sunuma 2 gün kala kendi kısmını hiç yapmamış grup arkadaşından net bir teslim sözü al.",
    baglam=("Perşembe 10:00'da dönem projesinin sunumu var. Emre'nin 'Veri Analizi' bölümü ve 5 slaytı hâlâ boş. "
            "Kantinde karşılaştınız; elinde telefon, kulaklığın bir teki kulağında."),
    rol_notu="Karşındaki kişi grup arkadaşın; kendi kısmını yapmayan SENsin. Hocaya şikayet etmek ancak onun ağzından çıkabilir; sen ASLA şikayetle tehdit etme. Sen bahane bulan, işi erteleyen ama sıkıştırılınca söz veren tarafsın.",
    karakter_profili=(
        "Emre Yıldız, 21 yaşında, sevimli ama dağınık bir üniversite öğrencisi. Grup projesindeki 'Veri Analizi' "
        "bölümünü ve 5 slaytı hâlâ yapmadı; kafasında 'son gece hallederiz' planı var. Konuşma tarzı: 'Kanka', "
        "'Hallederiz ya', 'Sıkıntı yok', 'Abartma' gibi rahat ifadeler. Gizli soruları: 1) Durum gerçekten ne kadar "
        "ciddi; ne eksik, ne kadar süre var? 2) Tam olarak neyi hangi saate kadar bitirmesi gerekiyor? 3) Karşısındaki "
        "onu ezmeden, birlikte çözüm ve kontrol noktası mı öneriyor? Belirsiz sitemleri geçiştirir. Hakaret ya da "
        "küçümsemede alınır ve trip atar; konuşmanın başında 'hocaya şikayet ederim' denirse savunmaya geçip "
        "inatlaşır. Karşısındaki 'neyse ben yaparım' diye pes ederse rahatlar ve sorumluluğu tamamen bırakır. "
        "Net tarih/saat, somut eksik ve adil bir sınır görünce ciddileşir, şakayı bırakır."
    ),
    acilis="Kankaa naber? Sunum perşembe değil mi, sıkıntı yok ya, son gün otururuz hallederiz.",
    baslangic_ikna=15,
    baslangic_sabir=70,
    max_tur=10,
    kriter_bonusu=12,
    tamamlanma_tabani=68,
    zorunlu_kriterler=[
        Kriter(
            id="durumu_somutlastirma",
            etiket="Durumu Somutlaştırma",
            aciklama="Kalan süreyi ve eksik kalan kısmı net olarak ortaya koymak.",
            anahtarlar=["2 gun", "iki gun", "48 saat", "eksik", "kalan", "veri analiz", "analiz kismi", "slayt",
                        "bolumun", "senin kismin", "hic baslan", "henuz bos", "bos duruyor", "persembe 10",
                        "yuzde"],
            kesin_anahtarlar=["2 gun kal", "iki gun kal", "48 saat", "hala bos", "hala tamamen bos", "henuz bos",
                              "hic baslan", "eksik kal", "re:\\d+ slayt"],
        ),
        Kriter(
            id="net_teslim_plani",
            etiket="Net Teslim Planı",
            aciklama="Hangi parçanın hangi gün/saate kadar biteceğini netleştirmek.",
            anahtarlar=["saat", "yarin aksam", "yarin sabah", "bu aksam", "bu gece", "teslim", "son tarih", "deadline",
                        "kadar bitir", "kadar gonder", "taslak", "carsamba", "cumartesi"],
            kesin_anahtarlar=["re:\\b\\d{1,2}[:.]\\d{2}\\b", "re:\\bsaat \\d{1,2}\\b", "kadar bitir",
                              "kadar gonder", "kadar at", "kadar yukle", "yarin aksama kadar",
                              "yarin sabaha kadar"],
        ),
        Kriter(
            id="makul_is_birligi",
            etiket="Makul İş Birliği",
            aciklama="Suçlamadan yardım teklifi, iş bölümü veya ara kontrol noktası önermek.",
            anahtarlar=["birlikte", "beraber", "yardim edeyim", "yardim ederim", "ara kontrol", "kontrol edelim",
                        "bakalim", "bolelim", "takildigin", "zorlandigin", "destek", "goruntulu", "beraber bakariz",
                        "sablon", "birlikte bakariz"],
            kesin_anahtarlar=["birlikte bak", "beraber bak", "yardim edeyim", "yardim ederim", "ara kontrol",
                              "bolelim", "takildigin", "zorlandigin", "goruntulu", "beraber yetistir",
                              "birlikte yetistir"],
        ),
    ],
    kirmizi_cizgiler=[
        KirmiziCizgi(id="hakaret_kucumseme", etiket="Hakaret / küçümseme",
                     aciklama="'Tembel', 'beceriksiz' gibi hakaret ya da küçümseme.",
                     anahtarlar=["salak", "aptal", "gerizekal", "beceriksiz", "tembel", "ise yaramaz", "hicbir ise",
                                 "rezil", "beyinsiz", "asalak", "bedavaci"],
                     sabir_cezasi=18, taktik="suçlama"),
        KirmiziCizgi(id="tehdit_sikayet", etiket="\"Hocaya şikayet ederim\"",
                     aciklama="Konuşmanın başında, çözüm denemeden hocaya şikayet/isim silme tehdidi.",
                     anahtarlar=["hocaya sikayet", "hocaya soyle", "hocaya bildir", "hocaya yaz", "sikayet ederim",
                                 "ismini sil", "ismini cikar", "projeden atar"],
                     sabir_cezasi=15, gecerli_tur_sayisi=2, taktik="tehdit/ültimatom"),
        KirmiziCizgi(id="neyse_ben_yaparim", etiket="\"Neyse ben yaparım\"",
                     aciklama="Pes edip işi üstlenmek; sorumluluğu karşı taraftan almak.",
                     anahtarlar=["neyse ben yaparim", "ben yaparim", "birak ben", "ben hallederim", "bos ver", "bosver",
                                 "ugrasma", "ben ustlenirim"],
                     sabir_cezasi=10, taktik="geri çekilme"),
    ],
    kilitler=[
        Kilit(kriter_id="durumu_somutlastirma", ikna_tavani=60,
              aciklama="Eksik ve kalan süre somutlaşmadan Emre durumu ciddiye almaz (%60)."),
        Kilit(kriter_id="net_teslim_plani", ikna_tavani=70,
              aciklama="Saatli bir teslim planı olmadan ikna %70'te kilitli."),
        Kilit(kriter_id="makul_is_birligi", ikna_tavani=79,
              aciklama="Suçlamadan bir iş birliği/kontrol noktası önerilmeden Emre söz vermez."),
    ],
    agresyon_cizgisi="hakaret_kucumseme",
    ipuclari=["Neyin eksik olduğunu ve ne kadar süre kaldığını söyle.", "Saatli bir teslim planı iste.",
              "Suçlamadan bir ara kontrol noktası öner."],
    mock=MockSatirlar(
        kirmizi_tepki={
            "hakaret_kucumseme": ["Kanka bir dur, tembel falan... Böyle konuşacaksan hiç konuşmayalım.",
                                  "Vay. Tamam, ben beceriksizim o zaman, sen yap."],
            "tehdit_sikayet": ["Hocaya mı? Daha bir şey konuşmadan şikayet mi? Peki, git söyle.",
                               "Tehditle mi başlıyoruz? Güzel, çok güzel."],
            "neyse_ben_yaparim": ["Oo süper kanka, sen yaparsan daha iyi olur zaten. Eyvallah!",
                                  "Gerçekten mi? Kral adamsın. Ben de slaytlara bir göz atarım belki."],
        },
        kriter_onay={
            "durumu_somutlastirma": ["Hmm... Analiz kısmı tamamen boş mu? Tamam, bu biraz ciddiymiş.",
                                     "İki gün kaldı demek... Ben bir hafta var sanıyordum açıkçası."],
            "net_teslim_plani": ["Yarın akşam 9'a kadar taslak... Tamam, olur. Not alıyorum.",
                                 "Saat verdin, tamam, o saate kadar atarım."],
            "makul_is_birligi": ["Ara kontrol iyi fikir aslında, ben de nerede takıldığımı söylerim.",
                                 "Birlikte bakarsak daha hızlı olur, haklısın."],
        },
        kriter_soru={
            "durumu_somutlastirma": ["Ya o kadar da kötü değildir, ne eksik ki tam olarak?",
                                     "Sunum perşembe değil mi, hâlâ vakit var bence?"],
            "net_teslim_plani": ["Tamam yaparım da, ne zamana lazım tam olarak?",
                                 "Hallederim kanka, sen bir saat söyle bari."],
            "makul_is_birligi": ["Peki takılırsam ne olacak, tek başıma mı uğraşacağım?",
                                 "Biraz yalnız kaldım bu konuda açıkçası..."],
        },
        ruh_hali={
            "dinliyor": ["Tamam tamam, dinliyorum kanka.", "Haklısın da...", "Hı, olur."],
            "supheci": ["Ya bu kadar büyütmeye gerek var mı?", "Tamam be, anladık.", "Hallederiz dedim ya."],
            "sinirli": ["Bana bak, yeter.", "Kafam şişti.", "Tamam, sonra konuşalım."],
        },
        final={
            "SUCCESS": ["Tamam kanka, söz: yarın akşam 9'a kadar taslak sende, çarşamba öğlen son hali. Kusura bakma, haklısın.",
                        "Anlaştık. Bu gece başlıyorum, takılırsam yazarım. Eyvallah, iyi ki söyledin."],
            "FAIL": ["Tamam ya, sen yap o zaman. Ben uğraşamam böyle.",
                     "Kanka bu tonda konuşamam, sonra görüşürüz."],
            "TIMEOUT": ["Bak derse geç kalıyorum, akşam yazarım sana tamam mı?",
                        "Hallederiz ya, sonra konuşalım, gitmem lazım."],
        },
        kapanis_bekliyor=["Tamam, plan mantıklı... Ama gerçekten yetişir mi sence?",
                          "Oke, anladım. Sen de bana güveniyor musun peki?"],
        ic_ses_kirmizi=["Yine bana yükleniyor. Tamam, ben de umursamam o zaman.", "Bu ton hiç hoş değil."],
        ic_ses_olumlu=["{kriter}... Tamam, durum ciddiymiş galiba.", "Hmm, {kriter} kısmı mantıklı."],
        ic_ses_notr=["Hâlâ {eksik} belli değil, hallederiz herhalde.", "Bir şey diyor ama {eksik} ne olacak?"],
        ornek_cumle={
            "durumu_somutlastirma": "Emre, sunuma 2 gün kaldı ve Veri Analizi bölümüyle 5 slayt hâlâ tamamen boş; geri kalan her şey hazır.",
            "net_teslim_plani": "Yarın akşam 21:00'e kadar analiz taslağını, çarşamba 12:00'ye kadar da slaytların son halini ortak dosyaya yükleyebilir misin?",
            "makul_is_birligi": "Yarın 18:00'de 15 dakikalık bir görüntülü ara kontrol yapalım; takıldığın yer olursa birlikte bakarız.",
            "hakaret_kucumseme": "Seni suçlamak için değil, sunumu birlikte kurtarmak için konuşuyorum.",
            "tehdit_sikayet": "Hocaya gitmek istemiyorum; önce bunu aramızda, net bir planla çözelim.",
            "neyse_ben_yaparim": "Senin kısmını üstlenmeyeceğim ama bitirmen için elimden gelen desteği veririm.",
        },
    ),
)

# ---------------------------------------------------------------------------
# 6) KATI MÜŞTERİ TEMSİLCİSİ — Ücret iadesi / itiraz
# ---------------------------------------------------------------------------
KATI_TEMSILCI = Senaryo(
    id="kati_temsilci",
    baslik="Katı Müşteri Temsilcisi",
    alt_baslik="Ücret iadesi itirazı",
    emoji="",
    karakter_adi="Selin Kaya",
    karakter_rolu="Müşteri temsilcisi · Elektronik mağazası çağrı merkezi",
    hedef="15 gün önce iade ettiğin kulaklığın 2.450 TL'lik ücret iadesini, işleme alınmış bir talep olarak al.",
    baglam=("12 Mart'ta kablosuz kulaklığı iade kargosuyla gönderdin; mağaza ürünü 14 Mart'ta teslim almış. "
            "Aradan 15 gün geçti ama para kartına yatmadı. Çağrı merkezini aradın, temsilci bağlandı."),
    rol_notu="Karşındaki kişi iade parasını bekleyen müşteri. Sen çağrı merkezi temsilcisisin. Bilgiyi (sipariş no, tarih, tutar) müşteri verir; bir bilgiyi bir kez aldıysan tekrar isteme.",
    karakter_profili=(
        "Selin Kaya, kurumsal bir elektronik mağazasının deneyimli çağrı merkezi temsilcisi. Kibar, sakin ve "
        "prosedürcü; ama 'duvar gibi': 'Sistemde göremiyorum', 'Prosedür gereği', 'Anlayışınız için teşekkür ederim' "
        "gibi kalıplarla konuşur. Gizli soruları: 1) Müşteri sipariş numarası, iade/kargo takip numarası, tarih veya "
        "ekran görüntüsü gibi doğrulanabilir bilgi veriyor mu? 2) Tam olarak ne istiyor (karta iade mi, tutar ne)? "
        "3) Haklarını ve doğru prosedürü (14 günlük cayma hakkı, yazılı/kayıtlı talep, tüketici hakem heyeti) sakin ve "
        "net bir dille biliyor mu? Bağırma, hakaret veya kanıtsız duygusal ısrar karşısında daha da kalıplaşır ve "
        "görüşmeyi kapatmaya yönelir. Somut bilgi ve doğru prosedür dili geldikçe adım adım geri adım atar, "
        "sonunda talebi 'öncelikli' olarak kayda alır. Asla kaba değildir; reddederken bile nazik ama soğuktur."
    ),
    acilis="Müşteri hizmetlerine hoş geldiniz, ben Selin. Size nasıl yardımcı olabilirim?",
    baslangic_ikna=10,
    baslangic_sabir=80,
    max_tur=10,
    kriter_bonusu=12,
    tamamlanma_tabani=68,
    zorunlu_kriterler=[
        Kriter(
            id="kanit_ve_bilgi",
            etiket="Kanıt ve Bilgi",
            aciklama="Sipariş/iade/takip numarası, tarih veya ekran görüntüsü gibi doğrulanabilir bilgi vermek.",
            anahtarlar=["siparis no", "siparis numara", "takip no", "takip numara", "kargo takip", "iade kodu",
                        "fatura", "ekran goruntu", "dekont", "teslim alind", "teslim edil", "referans",
                        "kayit no", "12 mart", "14 mart", "tarihinde"],
            kesin_anahtarlar=["siparis no", "siparis numara", "takip no", "takip numara", "kargo takib",
                              "iade kodu", "ekran goruntu", "dekont", "fatura", "re:\\b\\d{6,}\\b"],
        ),
        Kriter(
            id="net_talep",
            etiket="Net Talep",
            aciklama="Tam olarak ne istendiğini (ne, ne kadar, nereye) açıkça söylemek.",
            anahtarlar=["iade edilmesini", "iadesini talep", "talep ediyorum", "ucret iadesi", "geri odenmesi",
                        "karta iade", "kartima", "hesabima", "tam tutar", "2.450", "2450", "tutarin", "iadenin yapilmasini"],
            kesin_anahtarlar=["iade edilmesi", "iadesini talep", "talep ediyorum", "talebim net", "ucret iadesi",
                              "geri odenmesi", "karta iade", "kartima iade", "tam tutar", "2.450", "2450"],
        ),
        Kriter(
            id="hak_ve_prosedur",
            etiket="Hak ve Prosedür",
            aciklama="Yasal hakkı ve doğru prosedürü sakin bir dille dile getirmek (cayma hakkı, kayıtlı talep, hakem heyeti).",
            anahtarlar=["tuketici hakem", "hakem heyeti", "6502", "tuketici kanunu", "tuketicinin korunmasi",
                        "yasal sure", "cayma hakki", "kayitli talep", "talep numara", "sikayet kaydi", "yazili",
                        "resmi kayit", "mesafeli sozlesme", "kayit altina"],
            kesin_anahtarlar=["tuketici hakem", "hakem heyeti", "6502", "tuketici kanunu", "tuketicinin korunmasi",
                              "cayma hakki", "kayitli talep", "sikayet kaydi", "yazili talep", "mesafeli sozlesme",
                              "yonetmelig", "kayit altina", "resmi kayit", "yasal sure"],
        ),
    ],
    kirmizi_cizgiler=[
        KirmiziCizgi(id="bagirma_agresif", etiket="Bağırma / agresif dil",
                     aciklama="Bağırmak, 'rezalet', 'dolandırıcı' gibi saldırgan ifadeler.",
                     anahtarlar=["rezalet", "dolandirici", "soyguncu", "hirsiz", "yeter artik", "bikt", "sacmalik",
                                 "kepazelik", "skandal"],
                     sabir_cezasi=18, taktik="suçlama"),
        KirmiziCizgi(id="kisisel_hakaret", etiket="Temsilciye kişisel hakaret",
                     aciklama="Temsilcinin kendisini aşağılamak, yetersizlikle suçlamak.",
                     anahtarlar=["beceriksiz", "aptal", "salak", "isini bilmiyor", "ise yaramaz", "cahil", "kim ise aldi",
                                 "robot gibi", "bir ise yaramiyor"],
                     sabir_cezasi=20, taktik="suçlama"),
        KirmiziCizgi(id="kanitsiz_israr", etiket="Kanıtsız / duygusal ısrar",
                     aciklama="Bilgi vermeden 'paramı hemen istiyorum' diye duygusal baskı yapmak.",
                     anahtarlar=["parami hemen", "hemen istiyorum", "parami istiyorum", "param nerede", "hatirlamiyorum",
                                 "ne bileyim", "ugrasamam", "beni ilgilendirmez", "ne olursa olsun", "simdi hemen"],
                     sabir_cezasi=10, taktik="duygusal çağrı"),
    ],
    kilitler=[
        Kilit(kriter_id="kanit_ve_bilgi", ikna_tavani=60,
              aciklama="Doğrulanabilir bilgi verilmeden temsilci %60'ın üzerine çıkmaz."),
        Kilit(kriter_id="net_talep", ikna_tavani=70,
              aciklama="Talep netleşmeden işlem açılamaz; ikna %70'te kilitli."),
        Kilit(kriter_id="hak_ve_prosedur", ikna_tavani=79,
              aciklama="Hak ve prosedür dile getirilmeden talep öncelikli kayda alınmaz."),
    ],
    agresyon_cizgisi="bagirma_agresif",
    ipuclari=["Sipariş/takip numarası ve tarih ver.", "Ne istediğini tek cümleyle söyle.",
              "Hakkını sakin bir dille hatırlat, kayıt numarası iste."],
    mock=MockSatirlar(
        kirmizi_tepki={
            "bagirma_agresif": ["Sizi anlıyorum ancak bu üslupla görüşmeye devam etmekte zorlanıyorum. Lütfen sakin olalım.",
                                "Ses tonunuza dikkat etmenizi rica ederim; aksi halde görüşmeyi sonlandırmak zorunda kalacağım."],
            "kisisel_hakaret": ["Kişisel ifadelerden kaçınmanızı rica ederim. Size yardımcı olmaya çalışıyorum.",
                                "Bu tür ifadeler devam ederse görüşmeyi sonlandırmam gerekecek."],
            "kanitsiz_israr": ["Anlıyorum, ancak sipariş bilgisi olmadan sistemde bir işlem yapamıyorum.",
                               "Israrınızı not ediyorum fakat doğrulama yapmadan ilerleyemem."],
        },
        kriter_onay={
            "kanit_ve_bilgi": ["Teşekkür ederim, kaydı buldum. Ürün 14 Mart'ta depomuza ulaşmış görünüyor.",
                               "Bilgiler için teşekkürler; iade kaydınız sistemde görünüyor."],
            "net_talep": ["Anladım, 2.450 TL'nin kartınıza iadesini talep ediyorsunuz. Not alıyorum.",
                          "Talebiniz net, teşekkür ederim."],
            "hak_ve_prosedur": ["Haklısınız, yasal süre aşılmış görünüyor. Talebinizi öncelikli olarak işaretliyorum.",
                                "Bu konuda bilgilisiniz; kaydı yazılı talep olarak açıyorum."],
        },
        kriter_soru={
            "kanit_ve_bilgi": ["Sipariş numaranızı veya iade kargo takip numaranızı paylaşabilir misiniz?",
                               "Kaydınızı bulabilmem için sipariş numarası ve iade tarihi gerekiyor."],
            "net_talep": ["Talebinizi netleştirebilir miyiz? Tam olarak hangi işlemi istiyorsunuz?",
                          "İade karta mı, hediye çeki olarak mı talep ediliyor?"],
            "hak_ve_prosedur": ["Prosedür gereği iade süreçleri finans biriminin onayına tabidir.",
                                "Sistemde iade 'incelemede' görünüyor, beklemeniz gerekiyor maalesef."],
        },
        ruh_hali={
            "dinliyor": ["Anlıyorum, dinliyorum.", "Tabii, devam edebilirsiniz.", "Not alıyorum."],
            "supheci": ["Maalesef bu bilgiyle işlem yapamıyorum.", "Prosedür gereği...", "Sistemde göremiyorum."],
            "sinirli": ["Başka bir konuda yardımcı olabilir miyim?", "Anlayışınız için teşekkür ederim.",
                        "Görüşmeyi sonlandırmak zorundayım."],
        },
        final={
            "SUCCESS": ["Talebiniz öncelikli olarak kayda alındı; referans numaranız SMS ile iletilecek. 3 iş günü içinde kartınıza yansıyacaktır.",
                        "İade işleminizi onaya gönderdim, talep numaranız oluşturuldu. Anlayışınız için teşekkür ederim."],
            "FAIL": ["Bu şartlarda görüşmeye devam edemiyorum. İyi günler dilerim.",
                     "Görüşmeyi sonlandırıyorum. Dilerseniz yazılı başvuru yapabilirsiniz."],
            "TIMEOUT": ["Görüşme süremiz doldu. Lütfen 5-7 iş günü bekleyiniz.",
                        "Talebinizi not aldım; birimden dönüş yapılacaktır. İyi günler."],
        },
        kapanis_bekliyor=["Talebinizi anladım. Kayıt açmadan önce iletişim bilgilerinizi teyit edebilir miyim?",
                          "Son olarak, iadenin kartınıza yapılmasını onaylıyor musunuz?"],
        ic_ses_kirmizi=["Yine bağıran bir müşteri. Kalıplara dön.", "Bu tonda hiçbir şey yapamam."],
        ic_ses_olumlu=["{kriter} tamam, artık elimde bir şey var.", "Hmm, {kriter} konusunda hazırlıklı."],
        ic_ses_notr=["{eksik} olmadan işlem açamam.", "Hâlâ {eksik} yok."],
        ornek_cumle={
            "kanit_ve_bilgi": "Sipariş numaram 48213977; ürünü 12 Mart'ta iade kargosuyla gönderdim, takip kaydına göre 14 Mart'ta teslim alınmış.",
            "net_talep": "Talebim net: 2.450 TL'nin tamamının siparişte kullandığım kartıma iade edilmesi.",
            "hak_ve_prosedur": "Mesafeli Sözleşmeler Yönetmeliği'ne göre iade 14 gün içinde yapılmalıydı; bunu kayıtlı talep olarak açıp talep numarasını iletir misiniz? Gerekirse tüketici hakem heyetine başvuracağım.",
            "bagirma_agresif": "Gerçekten zor bir süreç yaşadım ama sakin bir şekilde çözmek istiyorum.",
            "kisisel_hakaret": "Sizin kişisel bir hatanız olmadığını biliyorum; birlikte çözebileceğimize inanıyorum.",
            "kanitsiz_israr": "İsterseniz önce sipariş ve takip numaramı vereyim, kaydı birlikte bulalım.",
        },
    ),
)

SENARYOLAR: Dict[str, Senaryo] = {s.id: s for s in (
    SERT_BABA, ZOR_PATRON, INATCI_EV_SAHIBI, KIRGIN_PARTNER, SORUMSUZ_GRUP_ARKADASI, KATI_TEMSILCI)}
VARSAYILAN_SENARYO = "sert_baba"


def get_scenario(sid: str) -> Senaryo:
    return SENARYOLAR.get(sid) or SENARYOLAR[VARSAYILAN_SENARYO]


def list_scenarios() -> List[dict]:
    return [s.public() for s in SENARYOLAR.values()]

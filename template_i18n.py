#!/usr/bin/env python3
"""The owner's outreach template, translated into the nine languages the sender uses.

One structure everywhere: greeting, short opening, who Virgin One Herbs is, the
product sections that fit the company's activity, the "more products on request"
line, the specs/samples/quotations paragraph, a closing and the mailbox's own
signature (added by sender.py, never here).

Product names are the trade names used in each language.
"""

GREETING = {
    "EN": "Dear {company} team,",
    "DE": "Sehr geehrtes Team von {company},",
    "FR": "Bonjour l'équipe {company},",
    "ES": "Estimado equipo de {company},",
    "IT": "Gentile team di {company},",
    "PT": "Caro team da {company},",
    "NL": "Beste team van {company},",
    "PL": "Szanowni Państwo z {company},",
    "TR": "Sayın {company} ekibi,",
}

OPENINGS = {
    "EN": [
        "I hope you are doing well.",
        "I hope this message finds you well.",
        "I hope you are having a good week.",
        "I hope all is well on your side.",
    ],
    "DE": [
        "Ich hoffe, es geht Ihnen gut.",
        "Ich hoffe, Sie sind wohlauf.",
        "Ich hoffe, Sie hatten eine gute Woche.",
        "Ich hoffe, bei Ihnen läuft alles gut.",
    ],
    "FR": [
        "J'espère que vous allez bien.",
        "J'espère que ce message vous trouve en bonne santé.",
        "J'espère que votre semaine se passe bien.",
        "J'espère que tout va bien de votre côté.",
    ],
    "ES": [
        "Espero que se encuentren bien.",
        "Espero que este mensaje les encuentre bien.",
        "Espero que estén teniendo una buena semana.",
        "Espero que todo vaya bien por ahí.",
    ],
    "IT": [
        "Spero che stiate bene.",
        "Spero che questo messaggio vi trovi bene.",
        "Spero che stiate passando una buona settimana.",
        "Spero che vada tutto bene da voi.",
    ],
    "PT": [
        "Espero que estejam bem.",
        "Espero que esta mensagem os encontre bem.",
        "Espero que estejam a ter uma boa semana.",
        "Espero que tudo esteja a correr bem.",
    ],
    "NL": [
        "Ik hoop dat het goed met u gaat.",
        "Ik hoop dat deze e-mail u in goede gezondheid bereikt.",
        "Ik hoop dat u een goede week heeft.",
        "Ik hoop dat alles goed gaat bij u.",
    ],
    "PL": [
        "Mam nadzieję, że wszystko u Państwa w porządku.",
        "Mam nadzieję, że ten e-mail zastaje Państwa w dobrym zdrowiu.",
        "Mam nadzieję, że tydzień układa się dobrze.",
        "Mam nadzieję, że u Państwa wszystko idzie dobrze.",
    ],
    "TR": [
        "Umarım iyisinizdir.",
        "Umarım bu mesaj sizi iyi bulur.",
        "Umarım güzel bir hafta geçiriyorsunuz.",
        "Umarım her şey yolundadır.",
    ],
}

INTROS = {
    "EN": [
        "Virgin One Herbs is an Egyptian exporter and supplier specializing in Egyptian herbs, spices, seeds, herbal teas, and dehydrated vegetables, serving importers, manufacturers, wholesalers, and distributors worldwide.",
        "We are an Egyptian exporter and supplier of herbs, spices, seeds, herbal teas and dehydrated vegetables, serving importers, manufacturers, wholesalers and distributors worldwide.",
        "Virgin One Herbs exports and supplies Egyptian herbs, spices, seeds, herbal teas and dehydrated vegetables to importers, manufacturers, wholesalers and distributors worldwide.",
        "As an Egyptian exporter and supplier, we serve importers, manufacturers, wholesalers and distributors worldwide with herbs, spices, seeds, herbal teas and dehydrated vegetables.",
    ],
    "DE": [
        "Virgin One Herbs ist ein ägyptischer Exporteur und Lieferant von ägyptischen Kräutern, Gewürzen, Saaten, Kräutertees und getrocknetem Gemüse und beliefert Importeure, Hersteller, Großhändler und Distributoren weltweit.",
        "Wir sind ein ägyptischer Exporteur und Lieferant von Kräutern, Gewürzen, Saaten, Kräutertees und getrocknetem Gemüse und arbeiten mit Importeuren, Herstellern, Großhändlern und Distributoren weltweit zusammen.",
        "Virgin One Herbs exportiert und liefert ägyptische Kräuter, Gewürze, Saaten, Kräutertees und getrocknetes Gemüse an Importeure, Hersteller, Großhändler und Distributoren weltweit.",
        "Als ägyptischer Exporteur und Lieferant beliefern wir Importeure, Hersteller, Großhändler und Distributoren weltweit mit Kräutern, Gewürzen, Saaten, Kräutertees und getrocknetem Gemüse.",
    ],
    "FR": [
        "Virgin One Herbs est un exportateur et fournisseur égyptien spécialisé dans les herbes, épices, graines, infusions et légumes déshydratés d'Égypte, au service des importateurs, fabricants, grossistes et distributeurs du monde entier.",
        "Nous sommes un exportateur et fournisseur égyptien d'herbes, d'épices, de graines, d'infusions et de légumes déshydratés, au service des importateurs, fabricants, grossistes et distributeurs du monde entier.",
        "Virgin One Herbs exporte et fournit des herbes, épices, graines, infusions et légumes déshydratés d'Égypte aux importateurs, fabricants, grossistes et distributeurs du monde entier.",
        "Exportateur et fournisseur égyptien, nous approvisionnons les importateurs, fabricants, grossistes et distributeurs du monde entier en herbes, épices, graines, infusions et légumes déshydratés.",
    ],
    "ES": [
        "Virgin One Herbs es un exportador y proveedor egipcio especializado en hierbas, especias, semillas, infusiones y verduras deshidratadas de Egipto, al servicio de importadores, fabricantes, mayoristas y distribuidores de todo el mundo.",
        "Somos un exportador y proveedor egipcio de hierbas, especias, semillas, infusiones y verduras deshidratadas, al servicio de importadores, fabricantes, mayoristas y distribuidores de todo el mundo.",
        "Virgin One Herbs exporta y suministra hierbas, especias, semillas, infusiones y verduras deshidratadas de Egipto a importadores, fabricantes, mayoristas y distribuidores de todo el mundo.",
        "Como exportador y proveedor egipcio, abastecemos a importadores, fabricantes, mayoristas y distribuidores de todo el mundo con hierbas, especias, semillas, infusiones y verduras deshidratadas.",
    ],
    "IT": [
        "Virgin One Herbs è un esportatore e fornitore egiziano specializzato in erbe, spezie, semi, tisane e verdure disidratate egiziane, al servizio di importatori, produttori, grossisti e distributori in tutto il mondo.",
        "Siamo un esportatore e fornitore egiziano di erbe, spezie, semi, tisane e verdure disidratate, al servizio di importatori, produttori, grossisti e distributori in tutto il mondo.",
        "Virgin One Herbs esporta e fornisce erbe, spezie, semi, tisane e verdure disidratate egiziane a importatori, produttori, grossisti e distributori in tutto il mondo.",
        "Come esportatore e fornitore egiziano riforniamo importatori, produttori, grossisti e distributori di tutto il mondo con erbe, spezie, semi, tisane e verdure disidratate.",
    ],
    "PT": [
        "A Virgin One Herbs é uma exportadora e fornecedora egípcia especializada em ervas, especiarias, sementes, infusões e legumes desidratados do Egito, ao serviço de importadores, fabricantes, grossistas e distribuidores em todo o mundo.",
        "Somos uma exportadora e fornecedora egípcia de ervas, especiarias, sementes, infusões e legumes desidratados, ao serviço de importadores, fabricantes, grossistas e distribuidores em todo o mundo.",
        "A Virgin One Herbs exporta e fornece ervas, especiarias, sementes, infusões e legumes desidratados do Egito a importadores, fabricantes, grossistas e distribuidores em todo o mundo.",
        "Como exportadora e fornecedora egípcia, abastecemos importadores, fabricantes, grossistas e distribuidores de todo o mundo com ervas, especiarias, sementes, infusões e legumes desidratados.",
    ],
    "NL": [
        "Virgin One Herbs is een Egyptische exporteur en leverancier van Egyptische kruiden, specerijen, zaden, kruidenthee en gedroogde groenten, voor importeurs, fabrikanten, groothandels en distributeurs wereldwijd.",
        "Wij zijn een Egyptische exporteur en leverancier van kruiden, specerijen, zaden, kruidenthee en gedroogde groenten, voor importeurs, fabrikanten, groothandels en distributeurs wereldwijd.",
        "Virgin One Herbs exporteert en levert Egyptische kruiden, specerijen, zaden, kruidenthee en gedroogde groenten aan importeurs, fabrikanten, groothandels en distributeurs wereldwijd.",
        "Als Egyptische exporteur en leverancier voorzien wij importeurs, fabrikanten, groothandels en distributeurs wereldwijd van kruiden, specerijen, zaden, kruidenthee en gedroogde groenten.",
    ],
    "PL": [
        "Virgin One Herbs to egipski eksporter i dostawca egipskich ziół, przypraw, nasion, herbat ziołowych i suszonych warzyw, współpracujący z importerami, producentami, hurtowniami i dystrybutorami na całym świecie.",
        "Jesteśmy egipskim eksporterem i dostawcą ziół, przypraw, nasion, herbat ziołowych i suszonych warzyw, obsługującym importerów, producentów, hurtownie i dystrybutorów na całym świecie.",
        "Virgin One Herbs eksportuje i dostarcza egipskie zioła, przyprawy, nasiona, herbaty ziołowe i suszone warzywa importerom, producentom, hurtowniom i dystrybutorom na całym świecie.",
        "Jako egipski eksporter i dostawca zaopatrujemy importerów, producentów, hurtownie i dystrybutorów na całym świecie w zioła, przyprawy, nasiona, herbaty ziołowe i suszone warzywa.",
    ],
    "TR": [
        "Virgin One Herbs; Mısır'dan bitkiler, baharatlar, tohumlar, bitki çayları ve kurutulmuş sebzeler konusunda uzmanlaşmış bir Mısırlı ihracatçı ve tedarikçidir; dünya genelinde ithalatçılar, üreticiler, toptancılar ve distribütörlerle çalışır.",
        "Biz, bitkiler, baharatlar, tohumlar, bitki çayları ve kurutulmuş sebzeler alanında çalışan bir Mısırlı ihracatçı ve tedarikçiyiz; dünya genelinde ithalatçılar, üreticiler, toptancılar ve distribütörlere hizmet veriyoruz.",
        "Virgin One Herbs, Mısır'dan bitkiler, baharatlar, tohumlar, bitki çayları ve kurutulmuş sebzeler ihraç eder ve dünya genelinde ithalatçılara, üreticilere, toptancılara ve distribütörlere tedarik eder.",
        "Bir Mısırlı ihracatçı ve tedarikçi olarak dünya genelinde ithalatçıları, üreticileri, toptancıları ve distribütörleri bitkiler, baharatlar, tohumlar, bitki çayları ve kurutulmuş sebzelerle buluşturuyoruz.",
    ],
}

HEADING = {
    "EN": "Products We Supply", "DE": "Unser Sortiment", "FR": "Nos produits",
    "ES": "Nuestros productos", "IT": "I nostri prodotti", "PT": "Os nossos produtos",
    "NL": "Ons assortiment", "PL": "Nasza oferta", "TR": "Ürünlerimiz",
}

MORE = {
    "EN": "...and many more products available upon request.",
    "DE": "...und viele weitere Produkte auf Anfrage.",
    "FR": "...et de nombreux autres produits sur demande.",
    "ES": "...y muchos más productos disponibles bajo pedido.",
    "IT": "...e molti altri prodotti disponibili su richiesta.",
    "PT": "...e muitos outros produtos disponíveis a pedido.",
    "NL": "...en vele andere producten op aanvraag.",
    "PL": "...oraz wiele innych produktów na zamówienie.",
    "TR": "...ve talep üzerine çok daha fazlası.",
}

SPECS = {
    "EN": "Product specifications, samples, and competitive quotations are available upon request. "
          "Should any of our products match your current sourcing needs, we would be delighted to "
          "discuss potential business opportunities with your company.",
    "DE": "Produktspezifikationen, Muster und wettbewerbsfähige Angebote sind auf Anfrage erhältlich. "
          "Sollten unsere Produkte zu Ihrem aktuellen Beschaffungsbedarf passen, würden wir uns freuen, "
          "mit Ihrem Unternehmen über eine mögliche Zusammenarbeit zu sprechen.",
    "FR": "Spécifications produit, échantillons et offres compétitives disponibles sur demande. Si nos "
          "produits correspondent à vos besoins d'approvisionnement actuels, nous serions ravis "
          "d'échanger avec votre société sur des opportunités commerciales.",
    "ES": "Especificaciones de producto, muestras y cotizaciones competitivas disponibles bajo pedido. "
          "Si alguno de nuestros productos se ajusta a sus necesidades actuales de suministro, será un "
          "placer conversar con su empresa sobre posibles oportunidades de negocio.",
    "IT": "Specifiche di prodotto, campioni e offerte competitive sono disponibili su richiesta. Se i "
          "nostri prodotti fossero in linea con le vostre esigenze di approvvigionamento, saremo lieti di "
          "valutare insieme possibili opportunità commerciali.",
    "PT": "Especificações de produto, amostras e cotações competitivas disponíveis a pedido. Se algum dos "
          "nossos produtos corresponder às suas necessidades atuais de fornecimento, teremos todo o gosto "
          "em conversar com a sua empresa sobre potenciais oportunidades de negócio.",
    "NL": "Productspecificaties, monsters en concurrerende offertes zijn op aanvraag beschikbaar. Als onze "
          "producten aansluiten bij uw huidige inkoopbehoeften, gaan we graag met uw bedrijf in gesprek "
          "over mogelijke samenwerking.",
    "PL": "Specyfikacje produktów, próbki i konkurencyjne oferty dostępne na zamówienie. Jeśli nasze "
          "produkty odpowiadają Państwa obecnym potrzebom zaopatrzeniowym, chętnie porozmawiamy o "
          "możliwej współpracy.",
    "TR": "Ürün spesifikasyonları, numuneler ve rekabetçi fiyat teklifleri talep üzerine sunulur. "
          "Ürünlerimiz mevcut tedarik ihtiyaçlarınıza uyuyorsa, şirketinizle olası iş fırsatlarını "
          "görüşmekten memnuniyet duyarız.",
}

CLOSINGS = {
    "EN": ["We look forward to hearing from you.", "We would be glad to hear from you.",
           "Looking forward to your reply."],
    "DE": ["Wir freuen uns auf Ihre Rückmeldung.", "Wir würden uns über eine Antwort freuen.",
           "Wir freuen uns auf Ihre Antwort."],
    "FR": ["Nous espérons avoir de vos nouvelles.", "Au plaisir de vous lire.",
           "Dans l'attente de votre réponse."],
    "ES": ["Esperamos tener noticias suyas.", "Quedamos a la espera de su respuesta.",
           "Esperamos su respuesta."],
    "IT": ["Restiamo in attesa di un vostro riscontro.", "Saremo lieti di ricevere un vostro riscontro.",
           "In attesa di una vostra risposta."],
    "PT": ["Aguardamos o seu contacto.", "Ficamos a aguardar a sua resposta.", "Esperamos notícias suas."],
    "NL": ["Wij horen graag van u.", "Wij kijken uit naar uw reactie.", "In afwachting van uw antwoord."],
    "PL": ["Czekamy na Państwa wiadomość.", "Będziemy wdzięczni za odpowiedź.",
           "Z niecierpliwością czekamy na odpowiedź."],
    "TR": ["Sizden haber bekliyoruz.", "Yanıtınızı bekliyoruz.", "Cevabınızı sabırsızlıkla bekliyoruz."],
}

REGARDS = {
    "EN": "Best regards,", "DE": "Mit freundlichen Grüßen", "FR": "Cordialement,",
    "ES": "Atentamente,", "IT": "Cordiali saluti,", "PT": "Com os melhores cumprimentos,",
    "NL": "Met vriendelijke groet,", "PL": "Z poważaniem,", "TR": "Saygılarımla,",
}

# section label variants: the same section never reads the same way twice
LABELS = {
    "EN": {"Herbs & Spices": ["Herbs & Spices", "Herbs and Spices", "Our Herbs & Spices",
                              "Egyptian Herbs & Spices"],
           "Seeds": ["Seeds", "Our Seeds", "Seeds (bulk)", "Egyptian Seeds"],
           "Herbal Teas (Tea Bag Cut)": ["Herbal Teas (Tea Bag Cut)", "Herbal Teas - Tea Bag Cut",
                                         "Herbal Teas (tea-bag cut)", "Tea Bag Cut Herbal Teas"],
           "Dehydrated Vegetables": ["Dehydrated Vegetables", "Dehydrated Vegetables (bulk)",
                                     "Our Dehydrated Vegetables"]},
    "DE": {"Herbs & Spices": ["Kräuter & Gewürze", "Kräuter und Gewürze", "Unsere Kräuter & Gewürze"],
           "Seeds": ["Saatgut", "Samen", "Unser Saatgut"],
           "Herbal Teas (Tea Bag Cut)": ["Kräutertees (Teebeutelschnitt)", "Kräutertees – Teebeutelschnitt"],
           "Dehydrated Vegetables": ["Getrocknetes Gemüse", "Gemüse, getrocknet"]},
    "FR": {"Herbs & Spices": ["Herbes & Épices", "Herbes et épices", "Nos herbes & épices"],
           "Seeds": ["Graines", "Nos graines", "Graines en vrac"],
           "Herbal Teas (Tea Bag Cut)": ["Infusions (coupe sachet)", "Infusions – coupe sachet"],
           "Dehydrated Vegetables": ["Légumes déshydratés", "Nos légumes déshydratés"]},
    "ES": {"Herbs & Spices": ["Hierbas y Especias", "Hierbas & especias", "Nuestras hierbas y especias"],
           "Seeds": ["Semillas", "Nuestras semillas", "Semillas a granel"],
           "Herbal Teas (Tea Bag Cut)": ["Infusiones (corte para bolsita)", "Infusiones – corte bolsita"],
           "Dehydrated Vegetables": ["Verduras deshidratadas", "Nuestras verduras deshidratadas"]},
    "IT": {"Herbs & Spices": ["Erbe e Spezie", "Erbe & spezie", "Le nostre erbe e spezie"],
           "Seeds": ["Semi", "I nostri semi", "Semi sfusi"],
           "Herbal Teas (Tea Bag Cut)": ["Tisane (taglio per filtro)", "Tisane – taglio filtro"],
           "Dehydrated Vegetables": ["Verdure disidratate", "Le nostre verdure disidratate"]},
    "PT": {"Herbs & Spices": ["Ervas e Especiarias", "Ervas & especiarias", "As nossas ervas e especiarias"],
           "Seeds": ["Sementes", "As nossas sementes", "Sementes a granel"],
           "Herbal Teas (Tea Bag Cut)": ["Infusões (corte para saqueta)", "Infusões – corte saqueta"],
           "Dehydrated Vegetables": ["Legumes desidratados", "Os nossos legumes desidratados"]},
    "NL": {"Herbs & Spices": ["Kruiden & Specerijen", "Kruiden en specerijen", "Onze kruiden & specerijen"],
           "Seeds": ["Zaden", "Onze zaden", "Zaden (bulk)"],
           "Herbal Teas (Tea Bag Cut)": ["Kruidenthee (theezakjesnede)", "Kruidenthee – theezakjesnede"],
           "Dehydrated Vegetables": ["Gedroogde groenten", "Onze gedroogde groenten"]},
    "PL": {"Herbs & Spices": ["Zioła i Przyprawy", "Zioła & przyprawy", "Nasze zioła i przyprawy"],
           "Seeds": ["Nasiona", "Nasze nasiona", "Nasiona luzem"],
           "Herbal Teas (Tea Bag Cut)": ["Herbaty ziołowe (cięcie do torebek)", "Herbaty ziołowe – cięcie do torebek"],
           "Dehydrated Vegetables": ["Suszone warzywa", "Nasze suszone warzywa"]},
    "TR": {"Herbs & Spices": ["Bitkiler ve Baharatlar", "Bitkiler & baharatlar", "Bitkilerimiz ve baharatlarımız"],
           "Seeds": ["Tohumlar", "Tohumlarımız", "Dökme tohumlar"],
           "Herbal Teas (Tea Bag Cut)": ["Bitki Çayları (poşet kesim)", "Bitki Çayları – poşet kesim"],
           "Dehydrated Vegetables": ["Kurutulmuş Sebzeler", "Kurutulmuş sebzelerimiz"]},
}

# product names per language, in the order of product_match.SECTIONS
NAMES = {
    "DE": {
        "Herbs & Spices": ["Kamille", "Pfefferminze", "Majoran", "Petersilie", "Hibiskus", "Basilikum",
                           "Rosmarin", "Salbei", "Thymian", "Grüne Minze", "Zitronengras", "Ringelblume",
                           "Koriander", "Dill", "Sellerie", "Olivenblätter", "Kurkuma", "Weihrauch"],
        "Seeds": ["Fenchel", "Anis", "Kümmel", "Koriandersamen", "Kreuzkümmel", "Bockshornklee",
                  "Schwarzkümmel", "Leinsamen", "Basilikum", "Sellerie", "Dill"],
        "Herbal Teas (Tea Bag Cut)": ["Kamille", "Pfefferminze", "Hibiskus", "Zitronengras", "Moringa"],
        "Dehydrated Vegetables": ["Zwiebeln", "Knoblauch", "Lauch"],
    },
    "FR": {
        "Herbs & Spices": ["Camomille", "Menthe poivrée", "Marjolaine", "Persil", "Hibiscus", "Basilic",
                           "Romarin", "Sauge", "Thym", "Menthe verte", "Citronnelle", "Souci",
                           "Coriandre", "Aneth", "Céleri", "Feuilles d'olivier", "Curcuma", "Oliban"],
        "Seeds": ["Fenouil", "Anis", "Carvi", "Coriandre", "Cumin", "Fenugrec", "Nigelle", "Lin",
                  "Basilic", "Céleri", "Aneth"],
        "Herbal Teas (Tea Bag Cut)": ["Camomille", "Menthe poivrée", "Hibiscus", "Citronnelle", "Moringa"],
        "Dehydrated Vegetables": ["Oignon", "Ail", "Poireau"],
    },
    "ES": {
        "Herbs & Spices": ["Manzanilla", "Menta piperita", "Mejorana", "Perejil", "Hibisco", "Albahaca",
                           "Romero", "Salvia", "Tomillo", "Hierbabuena", "Hierba de limón", "Caléndula",
                           "Cilantro", "Eneldo", "Apio", "Hojas de olivo", "Cúrcuma", "Olíbano"],
        "Seeds": ["Hinojo", "Anís", "Alcaravea", "Cilantro", "Comino", "Fenogreco", "Ajenuz", "Lino",
                  "Albahaca", "Apio", "Eneldo"],
        "Herbal Teas (Tea Bag Cut)": ["Manzanilla", "Menta piperita", "Hibisco", "Hierba de limón", "Moringa"],
        "Dehydrated Vegetables": ["Cebolla", "Ajo", "Puerro"],
    },
    "IT": {
        "Herbs & Spices": ["Camomilla", "Menta piperita", "Maggiorana", "Prezzemolo", "Ibisco", "Basilico",
                           "Rosmarino", "Salvia", "Timo", "Menta verde", "Lemongrass", "Calendula",
                           "Coriandolo", "Aneto", "Sedano", "Foglie di olivo", "Curcuma", "Olibano"],
        "Seeds": ["Finocchio", "Anice", "Carvi", "Coriandolo", "Cumino", "Fieno greco", "Nigella", "Lino",
                  "Basilico", "Sedano", "Aneto"],
        "Herbal Teas (Tea Bag Cut)": ["Camomilla", "Menta piperita", "Ibisco", "Lemongrass", "Moringa"],
        "Dehydrated Vegetables": ["Cipolla", "Aglio", "Porro"],
    },
    "PT": {
        "Herbs & Spices": ["Camomila", "Menta-pimenta", "Manjerona", "Salsa", "Hibisco", "Manjericão",
                           "Alecrim", "Sálvia", "Tomilho", "Hortelã-verde", "Capim-limão", "Calêndula",
                           "Coentros", "Endro", "Aipo", "Folhas de oliveira", "Cúrcuma", "Olíbano"],
        "Seeds": ["Funcho", "Anis", "Alcarávia", "Coentros", "Cominhos", "Feno-grego", "Nigella", "Linho",
                  "Manjericão", "Aipo", "Endro"],
        "Herbal Teas (Tea Bag Cut)": ["Camomila", "Menta-pimenta", "Hibisco", "Capim-limão", "Moringa"],
        "Dehydrated Vegetables": ["Cebola", "Alho", "Alho-francês"],
    },
    "NL": {
        "Herbs & Spices": ["Kamille", "Pepermunt", "Marjolein", "Peterselie", "Hibiscus", "Basilicum",
                           "Rozemarijn", "Salie", "Tijm", "Groene munt", "Citroengras", "Goudsbloem",
                           "Koriander", "Dille", "Selderij", "Olijfbladeren", "Kurkuma", "Wierook"],
        "Seeds": ["Venkel", "Anijs", "Karwij", "Koriander", "Komijn", "Fenegriek", "Zwarte komijn",
                  "Lijnzaad", "Basilicum", "Selderij", "Dille"],
        "Herbal Teas (Tea Bag Cut)": ["Kamille", "Pepermunt", "Hibiscus", "Citroengras", "Moringa"],
        "Dehydrated Vegetables": ["Ui", "Knoflook", "Prei"],
    },
    "PL": {
        "Herbs & Spices": ["Rumianek", "Mięta pieprzowa", "Majeranek", "Pietruszka", "Hibiskus", "Bazylia",
                           "Rozmaryn", "Szałwia", "Tymianek", "Mięta zielona", "Trawa cytrynowa",
                           "Nagietek", "Kolendra", "Koper", "Seler", "Liście oliwne", "Kurkuma",
                           "Olibanum"],
        "Seeds": ["Fenkuł", "Anyż", "Kminek", "Kolendra", "Kmin rzymski", "Kozieradka", "Czarnuszka",
                  "Len", "Bazylia", "Seler", "Koper"],
        "Herbal Teas (Tea Bag Cut)": ["Rumianek", "Mięta pieprzowa", "Hibiskus", "Trawa cytrynowa",
                                      "Moringa"],
        "Dehydrated Vegetables": ["Cebula", "Czosnek", "Por"],
    },
    "TR": {
        "Herbs & Spices": ["Papatya", "Nane", "Mercanköşk", "Maydanoz", "Hibiskus", "Fesleğen", "Biberiye",
                           "Adaçayı", "Kekik", "Yeşil nane", "Limon otu", "Aynısefa", "Kişniş", "Dereotu",
                           "Kereviz", "Zeytin yaprağı", "Zerdeçal", "Günlük"],
        "Seeds": ["Rezene", "Anason", "Frenk kimyonu", "Kişniş", "Kimyon", "Çemen otu", "Çörek otu",
                  "Keten tohumu", "Fesleğen", "Kereviz", "Dereotu"],
        "Herbal Teas (Tea Bag Cut)": ["Papatya", "Nane", "Hibiskus", "Limon otu", "Moringa"],
        "Dehydrated Vegetables": ["Soğan", "Sarımsak", "Pırasa"],
    },
}


EXPANDING = {
    "EN": [
        "We are continuously expanding our activity and can supply many more products than those listed above.",
        "Our activity keeps growing, and we can supply many more products than the ones listed above.",
        "We keep adding lines every season, so we can supply far more than the selection shown here.",
        "Our range grows year by year, and we can source many more products than those shown above.",
    ],
    "DE": [
        "Wir erweitern unsere Aktivität laufend und können weit mehr Produkte liefern als die oben genannten.",
        "Unser Angebot wächst ständig, und wir können weit mehr Produkte liefern als die oben aufgeführten.",
        "Wir erweitern unser Sortiment jede Saison und können deutlich mehr liefern als die hier gezeigte Auswahl.",
        "Unser Sortiment wächst von Jahr zu Jahr, und wir können weit mehr Produkte beschaffen als die oben genannten.",
    ],
    "FR": [
        "Nous développons continuellement notre activité et pouvons fournir bien plus de produits que ceux énumérés ci-dessus.",
        "Notre activité ne cesse de s'élargir et nous pouvons fournir bien plus de produits que ceux listés ci-dessus.",
        "Nous enrichissons notre gamme chaque saison et pouvons fournir bien plus que la sélection présentée ici.",
        "Notre gamme s'élargit d'année en année et nous pouvons approvisionner bien plus de produits que ceux ci-dessus.",
    ],
    "ES": [
        "Ampliamos nuestra actividad de forma continua y podemos suministrar muchos más productos que los indicados arriba.",
        "Nuestra actividad no deja de crecer y podemos suministrar muchos más productos que los enumerados arriba.",
        "Ampliamos nuestra gama cada temporada y podemos suministrar mucho más que la selección mostrada aquí.",
        "Nuestra gama crece año tras año y podemos abastecer muchos más productos que los indicados arriba.",
    ],
    "IT": [
        "Ampliamo costantemente la nostra attività e possiamo fornire molti più prodotti di quelli elencati sopra.",
        "La nostra attività cresce continuamente e possiamo fornire molti più prodotti di quelli sopra elencati.",
        "Ampliamo la nostra gamma ogni stagione e possiamo fornire molto più di quanto mostrato qui.",
        "La nostra gamma cresce di anno in anno e possiamo fornire molti più prodotti di quelli indicati sopra.",
    ],
    "PT": [
        "Estamos constantemente a ampliar a nossa atividade e podemos fornecer muitos mais produtos do que os indicados acima.",
        "A nossa atividade está em constante crescimento e podemos fornecer muitos mais produtos do que os listados acima.",
        "Alargamos a nossa gama a cada época e podemos fornecer muito mais do que a seleção aqui apresentada.",
        "A nossa gama cresce ano após ano e podemos fornecer muitos mais produtos do que os indicados acima.",
    ],
    "NL": [
        "Wij breiden onze activiteit voortdurend uit en kunnen veel meer producten leveren dan hierboven vermeld.",
        "Onze activiteit blijft groeien en wij kunnen veel meer producten leveren dan de hierboven genoemde.",
        "Wij breiden ons assortiment elk seizoen uit en kunnen veel meer leveren dan de selectie hierboven.",
        "Ons assortiment groeit jaar na jaar en wij kunnen veel meer producten leveren dan hierboven vermeld.",
    ],
    "PL": [
        "Stale rozszerzamy naszą działalność i możemy dostarczyć znacznie więcej produktów niż wymienione powyżej.",
        "Nasza działalność wciąż się rozwija i możemy dostarczyć znacznie więcej produktów niż te wymienione powyżej.",
        "Z każdym sezonem poszerzamy ofertę i możemy dostarczyć znacznie więcej niż przedstawiony tu wybór.",
        "Nasza oferta rośnie z roku na rok i możemy dostarczyć znacznie więcej produktów niż wymienione powyżej.",
    ],
    "TR": [
        "Faaliyet alanımızı sürekli genişletiyoruz ve yukarıda listelenenlerden çok daha fazla ürün tedarik edebiliyoruz.",
        "Faaliyet alanımız büyümeye devam ediyor ve yukarıda listelenenlerden çok daha fazla ürün tedarik edebiliyoruz.",
        "Her sezon ürün yelpazemizi genişletiyoruz ve burada gösterilenden çok daha fazlasını tedarik edebiliyoruz.",
        "Ürün yelpazemiz her yıl büyüyor ve yukarıda listelenenlerden çok daha fazla ürün tedarik edebiliyoruz.",
    ],
}

AWAIT = {
    "EN": [
        "We await your reply.",
        "We look forward to your reply.",
        "We would be glad to hear from you.",
        "We await your response with interest.",
    ],
    "DE": [
        "Wir warten auf Ihre Antwort.",
        "Wir freuen uns auf Ihre Antwort.",
        "Wir würden uns über eine Rückmeldung freuen.",
        "Wir erwarten Ihre Antwort mit Interesse.",
    ],
    "FR": [
        "Nous attendons votre réponse.",
        "Dans l'attente de votre réponse.",
        "Au plaisir de vous lire.",
        "Nous attendons votre retour avec intérêt.",
    ],
    "ES": [
        "Quedamos a la espera de su respuesta.",
        "Esperamos su respuesta.",
        "Será un placer recibir noticias suyas.",
        "Esperamos su respuesta con interés.",
    ],
    "IT": [
        "Attendiamo una vostra risposta.",
        "In attesa di una vostra risposta.",
        "Saremo lieti di ricevere un vostro riscontro.",
        "Attendiamo con interesse una vostra risposta.",
    ],
    "PT": [
        "Aguardamos a sua resposta.",
        "Ficamos a aguardar a sua resposta.",
        "Teremos todo o gosto em receber notícias suas.",
        "Aguardamos a sua resposta com interesse.",
    ],
    "NL": [
        "Wij wachten op uw antwoord.",
        "In afwachting van uw antwoord.",
        "Wij horen graag van u.",
        "Wij zien uw antwoord met belangstelling tegemoet.",
    ],
    "PL": [
        "Czekamy na Państwa odpowiedź.",
        "Z niecierpliwością czekamy na odpowiedź.",
        "Będziemy wdzięczni za odpowiedź.",
        "Z zainteresowaniem czekamy na Państwa odpowiedź.",
    ],
    "TR": [
        "Yanıtınızı bekliyoruz.",
        "Cevabınızı bekliyoruz.",
        "Sizden haber almaktan memnun oluruz.",
        "Yanıtınızı ilgiyle bekliyoruz.",
    ],
}

SUBJECTS = {
    "EN": [
        "Egyptian herbs and spices for {company}",
        "{company}: Egyptian herbs, spices and seeds",
        "Herbs, spices and seeds from Egypt — {company}",
        "Supply of Egyptian herbs for {company}",
        "Dried herbs and spices for {company}",
        "Virgin One Herbs — supply for {company}",
    ],
    "DE": [
        "Ägyptische Kräuter und Gewürze für {company}",
        "{company}: Kräuter, Gewürze und Saaten aus Ägypten",
        "Kräuter und Gewürze aus Ägypten – {company}",
        "Lieferung ägyptischer Kräuter für {company}",
        "Getrocknete Kräuter und Gewürze für {company}",
        "Virgin One Herbs – Angebot für {company}",
    ],
    "FR": [
        "Herbes et épices d'Égypte pour {company}",
        "{company} : herbes, épices et graines d'Égypte",
        "Herbes, épices et graines d'Égypte – {company}",
        "Approvisionnement en herbes égyptiennes pour {company}",
        "Herbes séchées et épices d'Égypte pour {company}",
        "Virgin One Herbs – offre pour {company}",
    ],
    "ES": [
        "Hierbas y especias de Egipto para {company}",
        "{company}: hierbas, especias y semillas de Egipto",
        "Hierbas, especias y semillas de Egipto – {company}",
        "Suministro de hierbas egipcias para {company}",
        "Hierbas secas y especias de Egipto para {company}",
        "Virgin One Herbs – oferta para {company}",
    ],
    "IT": [
        "Erbe e spezie dall'Egitto per {company}",
        "{company}: erbe, spezie e semi dall'Egitto",
        "Erbe, spezie e semi dall'Egitto – {company}",
        "Fornitura di erbe egiziane per {company}",
        "Erbe essiccate e spezie dall'Egitto per {company}",
        "Virgin One Herbs – offerta per {company}",
    ],
    "PT": [
        "Ervas e especiarias do Egito para {company}",
        "{company}: ervas, especiarias e sementes do Egito",
        "Ervas, especiarias e sementes do Egito – {company}",
        "Fornecimento de ervas egípcias para {company}",
        "Ervas secas e especiarias do Egito para {company}",
        "Virgin One Herbs – proposta para {company}",
    ],
    "NL": [
        "Egyptische kruiden en specerijen voor {company}",
        "{company}: kruiden, specerijen en zaden uit Egypte",
        "Kruiden, specerijen en zaden uit Egypte – {company}",
        "Levering van Egyptische kruiden voor {company}",
        "Gedroogde kruiden en specerijen uit Egypte voor {company}",
        "Virgin One Herbs – aanbod voor {company}",
    ],
    "PL": [
        "Egipskie zioła i przyprawy dla {company}",
        "{company}: zioła, przyprawy i nasiona z Egiptu",
        "Zioła, przyprawy i nasiona z Egiptu – {company}",
        "Dostawy egipskich ziół dla {company}",
        "Suszone zioła i przyprawy z Egiptu dla {company}",
        "Virgin One Herbs – oferta dla {company}",
    ],
    "TR": [
        "{company} için Mısır bitkileri ve baharatları",
        "{company}: Mısır'dan bitkiler, baharatlar ve tohumlar",
        "Mısır'dan bitkiler, baharatlar ve tohumlar – {company}",
        "{company} için Mısır bitkisi tedariki",
        "{company} için kurutulmuş Mısır bitkileri ve baharatları",
        "Virgin One Herbs – {company} için teklif",
    ],
}

SUPPORTED = sorted(GREETING)

# --------------------------------------------------------------------------- pools
# The wording pools live in data/pools/<LANG>.json so they can grow without touching
# this file. Each file holds: openings, intros, expanding, await, labels{section: [...]}.
def _load_pools():
    import json
    from pathlib import Path
    folder = Path(__file__).parent / "data" / "pools"
    if not folder.is_dir():
        return
    for f in sorted(folder.glob("*.json")):
        lang = f.stem.upper()
        if lang not in GREETING:
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("openings"):
            OPENINGS[lang] = list(d["openings"])
        if d.get("intros"):
            INTROS[lang] = list(d["intros"])
        if d.get("expanding"):
            EXPANDING[lang] = list(d["expanding"])
        if d.get("await"):
            AWAIT[lang] = list(d["await"])
        for section, labels in (d.get("labels") or {}).items():
            if labels:
                LABELS.setdefault(lang, {})[section] = list(labels)


_load_pools()

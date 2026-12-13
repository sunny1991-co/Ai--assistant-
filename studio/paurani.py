"""देव-असुर कथाएँ (owner: "bhagwanon aur shaitanon ki dhamakedar, realistic, cinematic video").

Well-known Puranic episodes, not invented ones. Each part's events below are the core events as the named text
tells them (checked against published translations and chapter summaries); the AI only retells these events in
lively Hindi and may not add names, boons, numbers, dialogue quotes or episodes. Pictures are respectful: the
deities radiant and dignified, the asuras fearsome warriors, never blood or gore.
"""

STYLE = ("Epic photorealistic cinematic mythological film still, IMAX quality, dramatic storm sky, volumetric god rays, "
         "dust and glowing embers in the air, divine golden light around the deity, strong foreground subject, "
         "deep background, highly detailed, realistic faces with natural skin texture and expressive eyes, true-to-life "
         "emotion, shot on 35mm cinema lens, camera pulled back, medium-wide framing, film grain, respectful, no blood, no gore, no text, no letters, no logos, ")

CATALOG = {
    "mahishasura": dict(
        name="माँ दुर्गा और महिषासुर", source="देवी माहात्म्य (मार्कण्डेय पुराण)",
        look=("Goddess Durga: radiant divine mother with many arms holding divine weapons, red silk sari, golden crown "
              "and ornaments, calm fierce eyes, riding a great lion. Mahishasura: towering dark asura warrior king with "
              "curved buffalo horns, black iron armour, red eyes; his army of asura warriors."),
        setting="An ancient battlefield under a dramatic storm sky, celestial palaces in the far distance",
        cast={"Goddess Durga": "Goddess Durga: radiant divine mother with many arms holding divine weapons, red silk sari, golden crown and ornaments, calm fierce eyes",
              "lion": "a great golden lion, the divine mount of the Goddess",
              "Mahishasura": "Mahishasura: towering dark asura warrior king with curved buffalo horns, black iron armour, red eyes",
              "asura army": "an army of asura warriors in dark armour",
              "devas": "radiant devas (gods) in golden ornaments and silk"},
        voices={"Goddess Durga": ("माँ दुर्गा", "divine"), "Mahishasura": ("महिषासुर", "asura")},   # who may speak (Hindi name, voice)
        beats=["महिषासुर को वरदान था कि उसे केवल एक स्त्री ही हरा सकती है। उसने छल और बल से देवताओं को हराकर स्वर्ग छीन लिया। "
               "तब देवताओं की रक्षा के लिए तेजस्वी देवी दुर्गा प्रकट हुईं। (मोड़: देवी ने महिषासुर की सेना को ललकारा)",
               "महिषासुर के सेनापतियों और सेना से देवी का भीषण युद्ध हुआ। युद्ध में देवी की साँसों से सैकड़ों-हज़ारों गण प्रकट होकर लड़ने लगे "
               "और असुर सेना हारने लगी। (मोड़: अब स्वयं महिषासुर रूप बदलता हुआ सामने आया)",
               "महिषासुर छल से बार-बार रूप बदलता रहा और अंत में भैंसे के रूप में देवी पर टूट पड़ा। देवी ने उसका वध किया और देवताओं को "
               "उनका स्वर्ग वापस मिला। सीख: अहंकार और अधर्म चाहे जितना बलवान हो, अंत में धर्म की जीत होती है।"]),
    "narasimha": dict(
        name="नृसिंह अवतार और हिरण्यकशिपु", source="श्रीमद्भागवत महापुराण (स्कंध 7)",
        look=("Prahlada: a calm, devoted young boy in simple saffron dhoti with folded hands. Hiranyakashipu: a mighty, "
              "arrogant asura king with dark skin, golden armour, crown and heavy gold ornaments, in a vast stone palace hall "
              "with huge carved pillars. Lord Narasimha: divine form with a lion's face and mane and a mighty human body, "
              "blazing golden light."),
        setting="A vast stone palace hall of an asura king with huge carved pillars, torches and a dark storm outside",
        cast={"Prahlada": "Prahlada: a calm, devoted young boy of about eight in a simple saffron dhoti, folded hands, peaceful face",
              "Hiranyakashipu": "Hiranyakashipu: a mighty, arrogant human-faced asura king with dark skin, black beard, golden armour, crown and heavy gold ornaments",
              "Lord Narasimha": "Lord Narasimha: the divine avatar with a majestic lion's head and flowing golden mane on a mighty four-armed human body, blazing golden aura, divine ornaments"},
        voices={"Prahlada": ("प्रह्लाद", "child"), "Hiranyakashipu": ("हिरण्यकशिपु", "asura"), "Lord Narasimha": ("भगवान नृसिंह", "divine")},   # who may speak (Hindi name, voice)
        beats=["हिरण्यकशिपु ने ब्रह्मा जी से वरदान पाया और स्वयं को अजेय समझकर भगवान का विरोधी बन गया। पर उसका अपना पुत्र प्रह्लाद "
               "भगवान विष्णु का अटल भक्त था। (मोड़: पिता ने क्रोध में प्रह्लाद को अपने दरबार में बुलाया)",
               "हिरण्यकशिपु ने प्रह्लाद से पूछा — क्या तुम्हारा भगवान इस खंभे में भी है? प्रह्लाद अडिग रहे। क्रोधित हिरण्यकशिपु ने खंभे पर "
               "प्रहार किया। (मोड़: खंभे के भीतर से भयानक गर्जना गूँजी)",
               "खंभे से भगवान नृसिंह प्रकट हुए — न पूरे मनुष्य, न पूरे सिंह। उन्होंने हिरण्यकशिपु को अपनी जाँघों पर रखकर उसका अंत किया। "
               "सीख: सच्ची भक्ति की रक्षा स्वयं भगवान करते हैं।"]),
    "samudra-manthan": dict(
        name="समुद्र मंथन", source="श्रीमद्भागवत महापुराण (स्कंध 8)",
        look=("A vast churning cosmic ocean under a dramatic sky; the great Mandara mountain as the churning rod, the giant "
              "serpent Vasuki wound around it as the rope; radiant devas on one side, mighty asura warriors on the other. "
              "Lord Vishnu as a colossal golden tortoise (Kurma); Lord Shiva with matted hair, crescent moon and blue throat; "
              "Mohini, a divinely beautiful form in shimmering silk holding a golden pot."),
        setting="A vast churning cosmic ocean under a dramatic sky; the great Mandara mountain as the churning rod with the giant serpent Vasuki wound around it",
        cast={"devas": "radiant devas (gods) in golden ornaments holding the serpent's tail",
              "asuras": "mighty asura warriors in dark armour holding the serpent's head",
              "Kurma": "Lord Vishnu as Kurma, a colossal golden divine tortoise beneath the mountain",
              "Lord Shiva": "Lord Shiva: serene ascetic god with matted hair, crescent moon, blue throat, rudraksha, trishul",
              "Mohini": "Mohini: a divinely beautiful form of Lord Vishnu in shimmering silk holding a golden pot of nectar",
              "Lord Vishnu": "Lord Vishnu: radiant four-armed blue god with crown, conch, chakra, mace and lotus"},
        voices={"Lord Shiva": ("महादेव", "deep"), "Lord Vishnu": ("भगवान विष्णु", "divine"), "Mohini": ("मोहिनी", "woman")},   # who may speak (Hindi name, voice)
        beats=["अमृत पाने के लिए देव और असुर मिलकर समुद्र मंथन को तैयार हुए। मंदराचल पर्वत मथानी बना और वासुकि नाग रस्सी। "
               "(मोड़: मंथन शुरू होते ही विशाल पर्वत समुद्र में डूबने लगा)",
               "भगवान विष्णु ने कूर्म यानी विशाल कछुए का रूप लेकर पर्वत को अपनी पीठ पर थाम लिया और मंथन फिर चला। "
               "(मोड़: तभी समुद्र से हलाहल नाम का भयंकर विष निकला जो सारे संसार को जलाने लगा)",
               "संसार की रक्षा के लिए भगवान शिव ने हलाहल विष पी लिया और नीलकंठ कहलाए। फिर अमृत निकला, असुरों ने उसे छीन लिया, "
               "तब भगवान विष्णु ने मोहिनी रूप में अमृत बाँटने का काम अपने हाथ लिया। सीख: दूसरों का दुख हरना ही सबसे बड़ी पूजा है।"]),
    "raktabija": dict(
        name="माँ काली और रक्तबीज", source="देवी माहात्म्य (मार्कण्डेय पुराण)",
        look=("Goddess Durga: radiant divine mother with many arms and divine weapons, red silk sari, golden crown. "
              "Goddess Kali: fierce dark-blue divine form, wild flowing hair, glowing eyes, garland, blazing aura. "
              "Raktabija: a huge asura warrior general in dark bronze armour; shadowy copies of him rising on the battlefield."),
        setting="A vast battlefield at dusk under a blood-red storm sky",
        cast={"Goddess Durga": "Goddess Durga: radiant divine mother with many arms and divine weapons, red silk sari, golden crown",
              "Goddess Kali": "Goddess Kali: fierce dark-blue divine form with wild flowing hair, glowing eyes and a blazing aura",
              "Raktabija": "Raktabija: a huge asura warrior general in dark bronze armour",
              "copies": "shadowy copies of the asura general rising from the ground"},
        voices={"Goddess Durga": ("माँ दुर्गा", "divine"), "Goddess Kali": ("माँ काली", "divine"), "Raktabija": ("रक्तबीज", "asura")},   # who may speak (Hindi name, voice)
        beats=["असुर सेनापति रक्तबीज को वरदान था कि उसके रक्त की जो बूँद धरती पर गिरेगी, उससे एक नया रक्तबीज पैदा हो जाएगा। "
               "वह देवी से युद्ध करने आया। (मोड़: पहले ही प्रहार पर धरती से नए रक्तबीज उठने लगे)",
               "देवी जितने प्रहार करतीं, धरती पर गिरती बूँदों से उतने ही नए रक्तबीज खड़े हो जाते और रणभूमि उनसे भर गई। "
               "(मोड़: तब देवी ने माँ काली को पुकारा)",
               "देवी ने माँ काली से कहा कि उसके रक्त की एक बूँद भी धरती पर न गिरे। माँ काली ने उसका रक्त पी लिया और नए बने असुरों को "
               "निगल लिया; रक्तबीज शक्तिहीन होकर मारा गया। सीख: बुराई के बीज को जड़ से मिटाना ज़रूरी है।"]),
    "kamsa": dict(
        name="श्रीकृष्ण और कंस", source="श्रीमद्भागवत महापुराण (स्कंध 10)",
        look=("Young Lord Krishna: dark-blue radiant youth with peacock feather in his crown and yellow silk dhoti; "
              "Balarama: fair, strong youth in blue silk. Kamsa: proud tyrant king of Mathura in a jewelled crown and dark "
              "royal robes on a high throne above a vast wrestling arena full of spectators; giant wrestlers Chanura and Mushtika."),
        setting="A vast wrestling arena in ancient Mathura full of spectators, a high royal throne above it",
        cast={"Krishna": "young Lord Krishna: dark-blue radiant youth with a peacock feather in his crown and yellow silk dhoti",
              "Balarama": "Balarama: fair, strong youth in blue silk",
              "Kamsa": "Kamsa: proud tyrant king of Mathura in a jewelled crown and dark royal robes",
              "Chanura": "Chanura: a giant muscular wrestler",
              "Mushtika": "Mushtika: a giant muscular wrestler",
              "elephant": "a huge armoured war elephant at the arena gate"},
        voices={"Krishna": ("श्रीकृष्ण", "deep"), "Balarama": ("बलराम", "elder"), "Kamsa": ("कंस", "asura")},   # who may speak (Hindi name, voice)
        beats=["कंस ने श्रीकृष्ण और बलराम को मथुरा के अखाड़े में बुलाया। अखाड़े के द्वार पर विशाल हाथी कुवलयापीड खड़ा था, "
               "जिसे श्रीकृष्ण ने मार गिराया। (मोड़: दोनों भाई अखाड़े में पहुँचे, जहाँ भयानक पहलवान खड़े थे)",
               "अखाड़े में श्रीकृष्ण का पहलवान चाणूर से और बलराम का मुष्टिक से मल्लयुद्ध हुआ, और दोनों पहलवान मारे गए। "
               "(मोड़: अब सबकी नज़र ऊँचे आसन पर बैठे कंस पर थी)",
               "श्रीकृष्ण ने कंस को उसके ऊँचे आसन से खींचकर अखाड़े के मंच पर पटका और उसका अंत किया। फिर दोनों भाई अपने माता-पिता से मिले। "
               "सीख: अत्याचार का अंत निश्चित होता है।"]),
}

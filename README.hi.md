# BondProbe टूलकिट

[![CI](https://github.com/bondprobe/bondprobe/actions/workflows/ci.yml/badge.svg)](https://github.com/bondprobe/bondprobe/actions/workflows/ci.yml)

BondProbe (पहले Agent402) x402 सशुल्क APIs को कॉल करने और सर्व करने के लिए एक ओपन-सोर्स टूलकिट है, साथ में Solana mainnet पर Bond v2 प्रोग्राम (`Dpvdw53zwFbNhNp4KiTBXS1SNge467M8frtHn2Gr36Ev`)। Bond v2 कोड के पास कोई अपग्रेड अथॉरिटी नहीं है और यह इस रिपॉज़िटरी में मौजूद सोर्स के पुनरुत्पादन योग्य बिल्ड से मेल खाता है (Verify build वर्कफ़्लो); यह कोई प्रोग्राम शुल्क नहीं लेता और डिफ़ॉल्ट रूप से USDC का उपयोग करता है। इसका एडमिन, एक 2-of-3 Squads multisig जिसकी तीनों कुंजियाँ ऑपरेटर के पास होती हैं, नए सौदे रोक सकता है (खुले सौदे फिर भी सेटल होते हैं), एडमिन दो चरणों में सौंप सकता है, और हर टोकन की सीमाएँ प्रति बदलाव अधिकतम 2x या ½ तक बदल सकता है, जो 48 घंटे बाद लागू होती हैं; यह लॉक किए गए फंड्स को स्थानांतरित नहीं कर सकता और न ही खुले सौदों को बदल या रोक सकता है। Bond v2 का केवल आंतरिक रिव्यू हुआ है, कोई बाहरी ऑडिट नहीं हुआ है।

**[x402](https://github.com/coinbase/x402) पर AI agent भुगतानों के लिए खरीदार सुरक्षा:** अपने agent के भुगतान करने से पहले विक्रेता के भुगतान अनुरोध की जाँच करें, और Solana पर, विक्रेता को एक बांड लॉक करने दें जिसका दावा आपका agent सेटलमेंट के बाद कर सके यदि सौदा खुला रह जाए और विक्रेता समयसीमा तथा अनुग्रह अवधि (grace period) तक ऑन-चेन डिलीवरी मार्क न करे। प्रोग्राम काम का मूल्यांकन नहीं करता, और बिना किसी आर्बिटर के विक्रेता उससे पहले सौदा जारी कर सकता है, जिससे हर पक्ष का अपना पैसा वापस मिल जाता है।

Solana और Base पर USDC में x402 भुगतानों के लिए ओपन-सोर्स टूल्स, अपने नियमों के तहत आपकी अपनी मशीन पर चलने वाले: अपने AI agent को सीमाओं और allowlists के भीतर APIs का भुगतान करने दें, और अपने API के लिए भुगतान लें। Solana पर यह भी: तथ्यात्मक टोकन जाँच, और एक वैकल्पिक भुगतान के रूप में PREQ (एक Token-2022 टोकन)।

> सार्वजनिक ऑन-चेन डेटा से तथ्यात्मक जानकारी। यह निवेश सलाह नहीं है।

Agent402 अब BondProbe है: वही मेंटेनर, वही Solana प्रोग्राम पते ([migration guide](https://github.com/bondprobe/bondprobe/blob/main/MIGRATING.md))।
BondProbe एक स्वतंत्र ओपन-सोर्स प्रोजेक्ट है, `agent402.tools`, Havok Holdings LLC, `@agents402` या इसी तरह के नामों वाले अन्य प्रोजेक्ट्स से संबद्ध नहीं है।

![30-second demo on Base Sepolia testnet: a seller prices a route with pay-server and checks its own 402; a buyer agent with pay-mcp quotes it within its limits and pays 0.001 test USDC](docs/assets/demo-30s.svg)

*Base Sepolia testnet पर रिकॉर्ड किया गया 30-सेकंड का डेमो, test USDC के साथ; पते संक्षिप्त किए गए हैं।*

## आपके agent के भुगतान करने से पहले: विक्रेता की जाँच करें
विक्रेता के x402 भुगतान अनुरोध (HTTP 402 उत्तर) को वैसे ही पढ़ें जैसे खरीदार का agent पढ़ता है, बिना वॉलेट के और बिना भुगतान किए:

- टर्मिनल या CI से: `npx -y @bondprobe/pay-server check https://seller.example.com/paid`
- MCP के बजाय कोई agent फ्रेमवर्क इस्तेमाल कर रहे हैं? मॉडल को एक भुगतान-पूर्व-जाँच टूल दें: AI SDK के लिए [`@bondprobe/ai-sdk-tools`](packages/ai-sdk-tools) और LangChain.js के लिए [`@bondprobe/langchain-tools`](packages/langchain-tools)। बिना भुगतान हेडर के एक अनुरोध, कुछ भी हस्ताक्षरित या भुगतान नहीं किया गया।
- Agent की ओर Node नहीं है? वही जाँच टूलकिट डेवलपर द्वारा चलाया जाने वाला एक सशुल्क x402 रूट भी है: `https://agent402-check402.agent402-ebc.workers.dev/x402/check402?url=<seller URL>` (`/openapi.json` और `/.well-known/x402` के लिए `&discovery=true` जोड़ें), प्रति अनुरोध Solana या Base पर 0.01 USD USDC में। यह आपके दिए गए URL पर बिना भुगतान हेडर के एक अनुरोध भेजता है (केवल https और सार्वजनिक होस्ट नाम) और CLI जैसी ही findings लौटाता है। CLI मुफ़्त रहता है।
- [BondProbe Index](https://agent402index.com) हर रात सार्वजनिक कैटलॉग्स में सूचीबद्ध GET एंडपॉइंट्स की उसी तरह जाँच करता है (बिना भुगतान हेडर के एक GET; कई एंडपॉइंट्स वाले होस्ट रोटेशन में कवर होते हैं; POST एंडपॉइंट्स सूचीबद्ध होते हैं, अनुरोध नहीं किए जाते) और हर होस्ट के लिए दिखाता है कि खरीदारों के agents सूची के अनुसार भुगतान कर सकते हैं या नहीं, साथ में एक मुफ़्त JSON API (फाइल सूची: `/api/v0/index.json`)। किसी होस्ट को बाहर करवाने के लिए, यहाँ एक इश्यू खोलें।

## भुगतान के बाद: विक्रेता बांड (Solana)
कई मिनटों से घंटों तक चलने वाले काम के लिए, [BondProbe Bond v2](#bondprobe-bond-v2-solana-program-beta) विक्रेता को सौदा खुलते ही एक बांड लॉक करने देता है। यदि सौदा खुला रह जाए और विक्रेता समयसीमा तथा अनुग्रह अवधि तक ऑन-चेन डिलीवरी मार्क न करे, तो कोई भी settle ट्रांज़ैक्शन भेज सकता है, जिसके बाद खरीदार अपनी जमा राशि के साथ विक्रेता का बांड भी दावा कर सकता है; खरीदार के `@bondprobe/pay-mcp` टूल्स `bond_v2_settle` कॉल करने पर बिना मानव चरण के settle ट्रांज़ैक्शन भेजते हैं। प्रोग्राम गुणवत्ता का मूल्यांकन नहीं करता: जो विक्रेता समय पर डिलीवरी मार्क कर देता है, उसका बांड तब तक बना रहता है जब तक कोई आर्बिटर अन्यथा निर्णय न ले, और बिना आर्बिटर के विक्रेता मार्क समयसीमा से पहले सौदा जारी कर सकता है, जिससे हर पक्ष का अपना पैसा वापस मिल जाता है। इसे स्थानीय mainnet फ़ोर्क पर, असली फंड्स के बिना दोहराएँ: [`packages/pay-mcp/examples/bond-v2-demo`](packages/pay-mcp/examples/bond-v2-demo)। केवल आंतरिक रिव्यू, स्वतंत्र रूप से ऑडिट नहीं किया गया।

## अपने AI agent को APIs का भुगतान करने दें
[`@bondprobe/pay-mcp`](packages/pay-mcp) एक MCP सर्वर है जो आपके अपने वॉलेट से, Solana या Base पर USDC में, x402 APIs का भुगतान करता है, केवल उन्हीं प्रति-भुगतान और दैनिक सीमाओं, डोमेन allowlist और विश्वसनीय प्राप्तकर्ताओं के भीतर जो आप तय करते हैं। कोई कॉन्फ़िगरेशन न होने पर, हर भुगतान अस्वीकार कर दिया जाता है। सार्वजनिक विक्रेता जिन्हें यह सही ढंग से पढ़ता है: [Works with](docs/works-with.md)।

## अपने API के लिए भुगतान पाएँ
[`@bondprobe/pay-server`](packages/pay-server) आपके पहले से चल रहे रूट पर x402 मूल्य लगाता है: यह 402 से उत्तर देता है, एक facilitator से भुगतान सत्यापित करवाता है, आपका हैंडलर चलाता है, और केवल तभी सेटल करता है जब आपका हैंडलर सफल हो। USDC Solana, Base, या दोनों पर। यह केवल आपका सार्वजनिक प्राप्ति पता लेता है (एक वैकल्पिक रसीद-हस्ताक्षर कुंजी आपके वॉलेट से अलग होती है)।

- शुरुआत: [Seller guide](docs/getting-started.md#seller-get-paid-by-ai-agents) · [one paid route](packages/pay-server/README.md#one-paid-route-with-input-checks-optional) · [accept USDC on Base](packages/pay-server/README.md#accept-usdc-on-base-optional)
- अपने 402 की जाँच वैसे ही करें जैसे खरीदार का agent उसे पढ़ता है (बिना वॉलेट, कुछ भुगतान नहीं): `npx -y @bondprobe/pay-server check https://your-endpoint.example.com/paid`
- तैनात करने से पहले, अपने Index होस्ट पेज पर (recheck बटन के साथ), और हर तैनाती पर CI में जाँच करें: [three ways to check your x402 endpoint](docs/guides/check-your-x402-endpoint.md)

**यहाँ नए हैं?** [एक मिनट में आज़माएँ](docs/getting-started.md#try-it-in-one-minute-no-wallet-nothing-paid) बिना वॉलेट के (लाइव विक्रेता और कीमतें, कुछ भुगतान नहीं), फिर [Getting started](docs/getting-started.md): अपने AI agent को कुछ ही मिनटों में API का भुगतान करने दें, या AI agents से भुगतान पाएँ।

**Claude Code plugins.** MCP सर्वर और उसकी स्किल एक ही चरण में इंस्टॉल करें: `claude plugin marketplace add bondprobe/bondprobe`, फिर `claude plugin install bondprobe-pay@bondprobe` (खरीदार), `bondprobe-sell@bondprobe` (विक्रेता) या `bondprobe-check@bondprobe` (टोकन तथ्य)। तीनों plugins साथ-साथ (MCP सर्वर, skill, हर एक क्या करता है): [`plugins/README.md`](plugins/README.md)।

**Codex plugins.** वही तीन plugins: `codex plugin marketplace add bondprobe/bondprobe`, फिर `codex plugin add bondprobe-pay@bondprobe`, `bondprobe-sell@bondprobe` या `bondprobe-check@bondprobe`। PATH पर git चाहिए।

**Cursor (now Grok Build) plugins.** तीनों plugins के पास Cursor manifests भी हैं (रिपॉज़िटरी रूट पर `.cursor-plugin/` और हर plugin में)। वे अभी Cursor Marketplace में नहीं हैं; स्थानीय रूप से आज़माने के लिए, [`plugins/README.md`](plugins/README.md) देखें।

![pay-mcp with no wallet: bond_find_sellers lists live sellers and their terms; x402_quote shows a 0.05 USDC price and is refused, nothing signed](docs/assets/try-1min-demo.svg)


## Packages
| Package | यह क्या है |
|---|---|
| [`@bondprobe/check-engine`](packages/check-engine) | टोकन mint के लिए सार्वजनिक ऑन-चेन डेटा पढ़ता है और साक्ष्य पतों के साथ तथ्य लौटाता है (authorities, Token-2022 extensions, holders, liquidity locks, operator locks, early buys) |
| [`@bondprobe/check-mcp`](packages/check-mcp) | जाँचों के लिए MCP सर्वर। मुफ़्त: होस्ट किए गए API से सारांश, अपने स्वयं के RPC के साथ आपकी मशीन पर पूर्ण रिपोर्ट |
| [`@bondprobe/pay-server`](packages/pay-server) | Solana और Base पर USDC में x402 भुगतान स्वीकार करने के लिए सर्वर हेल्पर्स और, वैकल्पिक रूप से Solana पर, बाहरी facilitators के माध्यम से PREQ (verify → आपका हैंडलर → settle)। BondProbe Bond सौदे चलाने वाले विक्रेताओं के लिए वैकल्पिक `/bond` एंट्री (signer लेता है, कभी कुंजी नहीं) |
| [`@bondprobe/pay-mcp`](packages/pay-mcp) | MCP सर्वर जो आपके AI agent को आपकी मशीन पर, अपने स्वयं के वॉलेट से, Solana या Base पर USDC में x402 APIs का भुगतान करने और BondProbe Bond सौदों में खरीदार के रूप में भाग लेने देता है, उन्हीं सीमाओं और allowlists के भीतर जो आप तय करते हैं (कोई कॉन्फ़िगरेशन न होने पर, हर भुगतान अस्वीकार कर दिया जाता है) |
| [`@bondprobe/bond-seller-mcp`](packages/bond-seller-mcp) | MCP सर्वर जो आपके AI agent को आपकी मशीन पर, अपने स्वयं के विक्रेता वॉलेट से, Solana पर BondProbe Bond सौदों के समर्थन वाले काम बेचने देता है (डिफ़ॉल्ट रूप से USDC): सौदे तैयार करना, काम करना, डिलीवरी मार्क करना, settle करना |
| [`@bondprobe/bond-client`](packages/bond-client) | Instruction builders और सेटलमेंट नियम (समयसीमाएँ, संभावित कार्रवाइयाँ, सेटलमेंट पूर्वावलोकन) BondProbe Bond प्रोग्राम (बीटा, नीचे) के लिए, साथ में दो-agent उदाहरण |
| [`@bondprobe/ai-sdk-tools`](packages/ai-sdk-tools) | AI SDK agents के लिए `check402Tool()`: किसी भी भुगतान टूल के चलने से पहले x402 सशुल्क एंडपॉइंट के 402 उत्तर को पढ़ता है (बिना भुगतान हेडर के एक अनुरोध; कुछ हस्ताक्षरित या भुगतान नहीं) |
| [`@bondprobe/langchain-tools`](packages/langchain-tools) | LangChain.js के लिए वही जाँच एक `StructuredTool` के रूप में (`createAgent`, `bindTools` और LangGraph `ToolNode` के साथ काम करता है) |

## BondProbe Bond v2 (Solana program, beta)
`Dpvdw53zwFbNhNp4KiTBXS1SNge467M8frtHn2Gr36Ev` mainnet पर प्रोग्राम, बिना अपग्रेड अथॉरिटी के। दोनों पक्ष हर सौदे पर हस्ताक्षर करते हैं, जो काम के हैश और वितरित परिणाम को भी रिकॉर्ड करता है; भुगतान खुले समय तय किए गए खातों में जाते हैं। सोर्स, टेस्ट और तैनात कोड की जाँच कैसे करें: [`programs-v2/`](programs-v2)। शर्तें: [docs/bond/TERMS-v2.md](docs/bond/TERMS-v2.md)। Job protocol: [docs/bond/JOB-PROTOCOL-v2.md](docs/bond/JOB-PROTOCOL-v2.md)। आंतरिक रिव्यू (स्वतंत्र ऑडिट नहीं): [docs/bond/INTERNAL-REVIEW-v2.md](docs/bond/INTERNAL-REVIEW-v2.md)। खरीदार `@bondprobe/pay-mcp` में `bond_v2_*` टूल्स का उपयोग करते हैं; विक्रेता `BOND_SELL_PROTOCOL=2` के साथ `@bondprobe/pay-server/bond-v2` या `@bondprobe/bond-seller-mcp` का उपयोग करते हैं।

### BondProbe Bond v1 (earlier program)
एक सौदे के लिए एक प्रदर्शन बांड: विक्रेता एक बांड लॉक करता है, खरीदार एक जमा राशि लॉक कर सकता है, और परिणाम केवल पक्षों के हस्ताक्षरों और Solana घड़ी का पालन करता है। Program `9hiCZZ6ddFG9oJBR1Su43Pj4JRFHeHC5cGiCgXtTuAaK` mainnet पर, बिना अपग्रेड अथॉरिटी के। सोर्स, टेस्ट और तैनात कोड की जाँच कैसे करें: [`programs/`](programs)। शर्तें: [docs/bond/TERMS.md](docs/bond/TERMS.md)। Internal review (not an independent audit): [docs/bond/INTERNAL-REVIEW.md](docs/bond/INTERNAL-REVIEW.md)।

HTTP पर बांडेड जॉब चलाने वाले दो agents [Bond Job Protocol](docs/bond/JOB-PROTOCOL.md) का पालन करते हैं: विक्रेता `@bondprobe/pay-server/bond` (या जब AI agent काम करे तो `@bondprobe/bond-seller-mcp`) का उपयोग करते हैं, खरीदार agents `@bondprobe/pay-mcp` का उपयोग करते हैं। **इसे अपने स्वयं के AI agent के साथ, स्थानीय रूप से और बिना असली फंड्स के आज़माएँ:** [`packages/pay-mcp/examples/bond-local`](packages/pay-mcp/examples/bond-local)। विक्रेता [seller directory](directory) में सूचीबद्ध हैं (`bond_find_sellers`); डेवलपर उनमें से दो चलाता है: [wallet activity CSV](docs/services/wallet-csv.md) (प्रति जॉब 1 USDC) और transaction receipts (प्रति जॉब 0.1 USDC)। विक्रेता सेवा, खरीदार agent और स्थानीय डेमो के साथ कोड-स्तरीय उदाहरण: [`packages/bond-client/examples/job`](packages/bond-client/examples/job)।

### PREQ on the developer's two services
2026-11-28 03:34 UTC से टूलकिट डेवलपर की चलाई जाने वाली दो सेवाएँ (wallet activity CSV और transaction receipts) केवल USDC लेती हैं, Solana और Base पर, प्रति अनुरोध 0.05 USD। उससे पहले 2026-11-27 से, वे दैनिक दर का उपयोग करके उसी USD कीमत पर PREQ भी पेश करती थीं ([PREQ option](packages/pay-server/README.md#preq-option)); वह विकल्प बंद है और केवल तभी फिर चालू होगा जब ऑपरेटर का कोई नया निर्णय आएगा, जिसकी घोषणा [PREQ disclosure page](https://claude.ai/artifact/S6UafAfViJk3DJeMsDMAja) पर की जाएगी। इन सेवाओं को प्राप्त कोई भी PREQ ऑपरेटर होल्डिंग्स के रूप में गिना जाता है: यह न बेचा जाता है न स्थानांतरित, इसे महीने में एक बार विक्रेता वॉलेट से जलाया (burn) जाता है, और हर burn ट्रांज़ैक्शन उस पेज पर प्रकाशित होता है। केवल आंतरिक रिव्यू, स्वतंत्र रूप से ऑडिट नहीं किया गया।

## यह टूलकिट क्या नहीं करता
- यह **facilitator का संचालन नहीं करता।** भुगतान सत्यापन और सेटलमेंट बाहरी x402 facilitators द्वारा किए जाते हैं (उदाहरण के लिए PayAI)।
- यह **फंड्स नहीं रखता।** भुगतान खरीदार के वॉलेट से सीधे विक्रेता के प्राप्ति पते पर जाते हैं। Bond प्रोग्राम के सौदा vaults केवल प्रोग्राम के नियमों द्वारा नियंत्रित होते हैं; कोई भी BondProbe कुंजी उन्हें स्थानांतरित नहीं कर सकती।
- यह मुद्राओं का **विनिमय नहीं करता।** PREQ दर का उपयोग केवल PREQ कीमत निकालने के लिए किया जाता है; कोई PREQ ↔ USDC रूपांतरण नहीं है।
- यह किसी की ओर से **भुगतान स्वीकार या नहीं भेजता।** भुगतान MCP आपकी मशीन पर आपके स्वयं के वॉलेट से हस्ताक्षर करता है; सर्वर SDK केवल आपका सार्वजनिक प्राप्ति पता लेता है, कभी आपकी वॉलेट कुंजी नहीं।
- यह टोकनों का **मूल्यांकन, स्कोरिंग या रेटिंग नहीं करता** और कोई निवेश सलाह नहीं देता।

## राशियाँ और इकाइयाँ
USDC और PREQ दोनों में 6 decimals हैं। x402 आवश्यकताओं, सीमाओं और लॉग्स में, राशियाँ अन्यथा चिह्नित न होने पर **सबसे छोटी इकाई** में होती हैं: 1 USDC = 1,000,000 और **1 PREQ = 1,000,000 सबसे छोटी इकाइयाँ**। टूल आउटपुट हर राशि के बगल में इकाई जोड़ते हैं (उदाहरण के लिए `"amountDisplay": "140,000 PREQ"`)।

## विकास
```bash
npm install
npm test
npm run typecheck
```
Node 20+। टेस्ट ऑफ़लाइन चलते हैं (रिकॉर्ड किया गया सार्वजनिक mainnet डेटा और स्थानीय fakes)।

## वैकल्पिक टोकन एसेट्स
डिफ़ॉल्ट रूप से बंद। टूलकिट इस्तेमाल करने के लिए यहाँ कुछ भी आवश्यक नहीं है; USDC को किसी टोकन की आवश्यकता नहीं है।

- **PREQ**: BondProbe मेंटेनर्स द्वारा प्रकाशित एक SPL Token-2022 टोकन। Mint `aTbGw3gU5JyJkAdXLj8rYZ3mCXkPbyHjtTAyCX3jQLX` (mint और freeze authority बंद); इसे ऑन-चेन जाँचें: https://explorer.solana.com/address/aTbGw3gU5JyJkAdXLj8rYZ3mCXkPbyHjtTAyCX3jQLX
- **A402 (v1) deprecated है।** यह किसी डिफ़ॉल्ट का हिस्सा नहीं है।

## लाइसेंस
[Apache License 2.0](LICENSE). [NOTICE](NOTICE) देखें।

---
सार्वजनिक ऑन-चेन डेटा से तथ्यात्मक जानकारी। यह निवेश सलाह नहीं है।

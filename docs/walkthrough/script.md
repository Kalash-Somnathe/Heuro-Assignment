# Walkthrough video script (3:16)

Narration for the walkthrough video. The video cuts to the next screen at the start time shown.

| # | Time | On screen | Voice |
|---|------|-----------|-------|
| 1 | 0:00–0:12 | Title card: Mataur, khasra 798 | This is my Heuro data normalization and knowledge graph submission, for village Mataur in Sardhana tehsil, Meerut. The parcel is khasra seven ninety-eight. |
| 2 | 0:12–0:28 | Pipeline diagram | The pipeline has five stages: fetch raw data from official sources, normalize it with documented rules, load it into PostGIS, build an RDF knowledge graph, and answer the six questions with queries. |
| 3 | 0:28–0:45 | Sources: Bhulekh record and BhuNaksha plot 798 | Ownership and area come from UP Bhulekh, and the plot location from BhuNaksha. Climate comes from NASA POWER, vegetation from MODIS, and roads, rail and canals from OpenStreetMap. Raw files are kept untouched. |
| 4 | 0:45–0:54 | Terminal: pipeline run and 78 tests passing | One command runs the whole pipeline, and seventy-eight automated tests check the rules and the results. |
| 5 | 0:54–1:15 | Normalization: before and after | Normalization: Devanagari names are kept as recorded, with a Latin spelling marked as estimated. The Hindi area text becomes a number and a unit. N H fifty-eight and N H three three four become one road with an alias. NASA's minus nine nine nine becomes null. |
| 6 | 1:15–1:25 | Provenance of one value | Every value is traceable: source, original text, normalized value, the rule applied, and a confidence label. |
| 7 | 1:25–1:38 | Database tables diagram | The data model keeps parcel, owner, village, tehsil, district, infrastructure and observations in separate tables, with geometry in PostGIS. |
| 8 | 1:38–1:50 | Ontology diagram | The ontology defines the relationships: a parcel is owned by owners, located in a village, near infrastructure, and has climate and satellite observations. |
| 9 | 1:50–2:03 | Q1: owners | Question one. Khasra seven ninety-eight has sixteen co-owners. The largest share is sixty-two out of two hundred fifty, and all shares add up to one. |
| 10 | 2:03–2:13 | Q2: area | Question two. The recorded area is zero point zero two five hectare, or two hundred fifty square metres. |
| 11 | 2:13–2:27 | Q3: village, tehsil, district | Question three. Village Mataur, one one eight six six one. Tehsil Sardhana, seven three two. District Meerut, one three eight. Uttar Pradesh. |
| 12 | 2:27–2:43 | Q4: nearby infrastructure | Question four. From the BhuNaksha plot, the nearest rail line is eighty-seven metres away, N H three three four is two hundred eighteen metres, and Daurala station is one point seven five kilometres. |
| 13 | 2:43–2:58 | Q5: climate and NDVI | Question five. October averaged twenty-three point six degrees with fifty-nine millimetres of rain. NDVI fell from about point seven in September to point five three in November. |
| 14 | 2:58–3:10 | Q6: knowledge graph | Question six. The knowledge graph links the parcel to its owners, khata, village, nearby assets and observations, queried with SPARQL. |
| 15 | 3:10–3:16 | Closing card | Everything is reproducible from the repository. Thank you. |

# Source register

[Health Basics](sample_documents/health-basics.pdf) covers sleep, handwashing and stroke awareness in four pages. Citations refer to pages in this handout. Its text and layout are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the author listed in the PDF and indicate any changes. The handout contains no agency artwork, logos or third-party illustrations.

| Pages | Subject | Evidence reviewed |
| --- | --- | --- |
| 1–2 | Adult sleep duration and sleep habits | [CDC, About Sleep](https://www.cdc.gov/sleep/about/index.html) |
| 3 | Washing hands with soap and water | [CDC, About Handwashing](https://www.cdc.gov/clean-hands/about/index.html) |
| 4 | Stroke signs and urgent care | [CDC, Signs and Symptoms of Stroke](https://www.cdc.gov/stroke/signs-symptoms/index.html) |

The CDC, ATSDR, HHS and U.S. Government do not endorse MedAI. See the [CDC reuse policy](https://www.cdc.gov/other/agencymaterials.html). The landing page uses a labeled example linked to the original sleep resource. The app does not claim to search CDC websites live.

The emergency rules also draw on [MedlinePlus guidance on breathing difficulty](https://www.medlineplus.gov/ency/article/003075.htm). They are deliberately conservative heuristics. No diagnostic accuracy is established.

Review every new PDF for accuracy, currency, jurisdiction, personal data, licensing and hostile instructions. Record the specific source URL and permission when uploading. A source field is a record of what the uploader asserted, not verification by the software.

## Private study topics

Courtesy of MedlinePlus from the National Library of Medicine. The [health topics XML](https://medlineplus.gov/xml.html) snapshot from December 18, 2026 supplies 1,017 English topic summaries, topic names, aliases and links. See the [reuse guidance](https://medlineplus.gov/about/using/usingcontent/). The dataset excludes licensed encyclopedia articles, drug monographs and images.

Rebuild the compressed index with the compact runtime and `python scripts/build_topics.py path/to/topics.xml path/to/onnx-directory`. The script normalizes the English summaries and adds 384-dimensional MiniLM vectors. Check the updated topic count and retrieval results before release. Each answer links to the source topic, which can change after indexing.

## Health Guide

The [18-page guide](sample_documents/health-guide.pdf) contains original MedAI explanations under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). CDC pages are sources for the facts. The guide includes no agency images or logos. The CDC, ATSDR, HHS and U.S. Government do not endorse MedAI. Page links appear in both the PDF and chat history. The following sources were checked in December 2026.

| Guide page | Topic | CDC source |
| --- | --- | --- |
| 1, 2, 3 | Diabetes | [Diabetes Basics](https://www.cdc.gov/diabetes/about/index.html) |
| 4 | Diabetes | [Symptoms of Diabetes](https://www.cdc.gov/diabetes/signs-symptoms/index.html) |
| 5 | Heart health | [About High Blood Pressure](https://www.cdc.gov/high-blood-pressure/about/index.html) |
| 6 | Heart health | [About Cholesterol](https://www.cdc.gov/cholesterol/about/index.html) |
| 7 | Kidney health | [Chronic Kidney Disease Basics](https://www.cdc.gov/kidney-disease/about/index.html) |
| 8 | Lung health | [About Asthma](https://www.cdc.gov/asthma/about/index.html) |
| 9 | Respiratory infections | [About Common Cold](https://www.cdc.gov/common-cold/about/index.html) |
| 10, 11 | Respiratory infections | [About Influenza](https://www.cdc.gov/flu/about/index.html) |
| 12 | Medicines | [Healthy Habits — Antibiotic Do's and Don'ts](https://www.cdc.gov/antibiotic-use/about/index.html) |
| 13 | Nutrition | [Tips for Healthy Eating for a Healthy Weight](https://www.cdc.gov/healthy-weight-growth/healthy-eating/index.html) |
| 14 | Physical activity | [About Physical Activity](https://www.cdc.gov/physical-activity/php/about/index.html) |
| 15, 16 | Mosquito-borne illness | [About Dengue](https://www.cdc.gov/dengue/about/index.html) |
| 17 | Mosquito-borne illness | [About Malaria](https://www.cdc.gov/malaria/about/index.html) |
| 18 | Tuberculosis | [About Tuberculosis](https://www.cdc.gov/tb/about/index.html) |

The page register is [guides.json](guides.json). Rebuild with `python scripts/build_guide.py` using ReportLab. Verify the PDF, the links and the generated output before release. Refreshing the PDF creates a new document hash. Retire obsolete versions through the admin dashboard.

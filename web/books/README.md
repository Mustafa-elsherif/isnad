# The books on the shelf

Three books about Egypt, from the [OpenITI](https://openiti.org) corpus. Each file holds the whole text of one digital
version, with where its chapters, its printed pages and its passages lie. `scripts/build_web.py` fetches the texts at
pinned commits, checks them by SHA-256, and writes these files the same way every time.

| File | Book | Author | The pages follow | Text |
|---|---|---|---|---|
| `ifada.json.gz` | الإفادة والاعتبار في الأمور المشاهدة والحوادث المعاينة بأرض مصر | عبد اللطيف البغدادي، ت ٦٢٩ هـ | مطبعة وادي النيل، القاهرة، ١٢٨٦ هـ | [OpenITI](https://github.com/OpenITI/0650AH/blob/5bb0f1f2827da43da64a2b8d6b05180bf722fca0/data/0629CabdLatifBaghdadi/0629CabdLatifBaghdadi.IfadaWaIctibar/0629CabdLatifBaghdadi.IfadaWaIctibar.Shamela0037031-ara1) |
| `khitat.json.gz` | المواعظ والاعتبار بذكر الخطط والآثار | تقي الدين المقريزي، ت ٨٤٥ هـ | دار الكتب العلمية، بيروت، ١٤١٨ هـ، ٤ أجزاء | [OpenITI](https://github.com/OpenITI/0850AH/blob/c0fc55c9525a8eaf48adac0257c9c465181fa509/data/0845Maqrizi/0845Maqrizi.Mawaciz/0845Maqrizi.Mawaciz.MAB02082022-ara1.completed) |
| `husn.json.gz` | حسن المحاضرة في تاريخ مصر والقاهرة | جلال الدين السيوطي، ت ٩١١ هـ | تحقيق محمد أبو الفضل إبراهيم، دار إحياء الكتب العربية، القاهرة، ١٣٨٧ هـ / ١٩٦٧ م، جزآن | [OpenITI](https://github.com/OpenITI/0925AH/blob/d09b86e88061df914c2ed4e0e5d733d339ce5381/data/0911Suyuti/0911Suyuti.HusnMuhadara/0911Suyuti.HusnMuhadara.Shamela0003283-ara1.completed) |

A page number in Isnad is the page of that edition, as OpenITI marks it. The digital texts came to OpenITI from the
Shamela library, and may differ from the printed page in small ways.

## Licence

**These files are not under the MIT licence of the code.** The OpenITI corpus is published under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), and these files are adapted from it: the marks of
the corpus are read and removed, with the editors' note numbers, and headings, pages and passages are recorded. They
are shared under the same licence: credit OpenITI, do not sell them, and share what you make from them alike.

Cite the corpus as: Lorenz Nigst, Maxim Romanov, Sarah Bowen Savant, Masoumeh Seydi and Peter Verkinderen,
*OpenITI: a Machine-Readable Corpus of Islamicate Texts*, Zenodo,
[doi:10.5281/zenodo.3082463](https://doi.org/10.5281/zenodo.3082463).

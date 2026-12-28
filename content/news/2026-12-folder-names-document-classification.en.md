---
title: How much does the folder tell you about a document?
date: 2026-12-28
source: https://seungwoo.datasec.work/blog/2026/folder-names-document-classification/
projects: ai-security-research
summary: When work documents are classified with local models, how much do the folder and file name add to the content? A comparison on 1,018 hand-labeled files, with and without fine-tuning the embedding model.
---

![Bar chart of accuracy. Content only: 58.8% with the embedding as is, 72.3% after fine-tuning. Folder and file name only: 68.2%. Both: 76.8% and 77.3%.](/assets/news/2026-12-folder-names-document-classification/accuracy-en.png "Accuracy on the same 1,018 files. With the embedding model as is, the folder and file name alone do better than the text alone.")

More and more people use AI services to find and manage their work documents. Documents that hold experiment designs, results and ideas for future research are hard to hand to an outside service, though, so we are trying local models that name the type and character of a document without it leaving our machines.

One question came up along the way. Files are not scattered at random; they sit in folders made by the owner's own rules. Do the folder and the file name then say something about a document, next to its content? A small experiment gave an answer.

## Method

![Diagram of the classification flow: file content and the folder plus file name are each turned into a vector by an embedding model, one of content, path or both is chosen, and a logistic regression names the document type.](/assets/news/2026-12-folder-names-document-classification/flow-en.png "Classification flow. Only the content-side embedding model is fine-tuned; the path side stays as it is.")

1,018 files from a work archive were labeled by hand with one of 18 types (R&D plan, request for proposals, paper and so on). The start of the text and the path string (folders and file name) were each turned into a vector by an embedding model (Qwen3-Embedding-0.6B), with a logistic regression on top. Scoring used five groups split by folder, so files of one folder never appear in both training and test. Fine-tuning used a LoRA adapter on the content-side embedding model only. Everything ran on local machines.

## Results

| What the classifier looks at | Embedding as is | After fine-tuning |
|---|---:|---:|
| Content only (start of the text) | 58.8% | 72.3% |
| Folder + file name only | 68.2% | - |
| Content + folder + file name | 76.8% | 77.3% |

With the embedding model as is, the folder and file name alone (68.2%) beat the text alone (58.8%), and the two together add 18.0 points to the text. The folder is a stronger signal than expected.

Fine-tuning changes the picture. The text alone then reaches 72.3%, and the path adds only 5.0 points. For a classifier that already sees the path, fine-tuning adds 0.5 points, which is no difference. The two gains do not add up, most likely because fine-tuning learns from the text much of what the path already says.

## When the folder cannot be trusted

![Line chart. As the share of files with a wrong path grows from 0% to 100%, accuracy with the embedding as is falls from 76.8% to 27.3%, while the fine-tuned classifier declines gently from 77.3% to 67.8%.](/assets/news/2026-12-folder-names-document-classification/wrong-path-en.png "Accuracy as more files carry the path of an unrelated folder. Dashed lines are classifiers that ignore the path.")

A classifier that leans on the folder suffers when the folder is wrong. With half of the test files given the path of an unrelated folder, the classifier with the embedding as is falls to 51.9%, below the text alone. The fine-tuned one holds 72.5%.

In the real archive, about 4% of files sat under a path that pointed to another type. Looking at them again, almost none were misfiled. The same type of document simply lives in folders of different character: an experiment design can sit in an experiment folder, a technical documents folder or an ideas folder. A folder describes the context a document is used in more than its type, and it helps only as far as the two overlap.

## Takeaways

- **Folder and file name**: a stronger signal than the text when a general embedding model is used as is
- **With fine-tuning**: either one gives a large gain, and both together stop near 77%
- **Which to choose**: for a well-filed archive the path is the cheaper route with no training; for folders that cannot be trusted, fine-tuning looks safer

These numbers come from one person's archive and one person's labels, and will differ elsewhere. We hope they are useful to others working on document classification.

---

The center's related work is listed on the [Research](/en/research/) page.

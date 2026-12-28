# Rahat AI — Dataset rights clarification request template v0.1

Use this request with dataset maintainers before downloading or ingesting a candidate. A dataset card badge alone is not sufficient when the corpus aggregates third-party text.

## Information to request

1. **Rights holder:** Who owns or controls rights in the raw source texts, annotations, translations, and synthetic/generated answers?
2. **Source-level provenance:** Can you provide the source URL/title/author/publisher and applicable license or permission for each source group or record?
3. **License scope:** Does the stated license apply to every text row, or only to the dataset code, schema, metadata, or annotations?
4. **Commercial model training:** Is use permitted to train, fine-tune, distill, evaluate, or otherwise improve a commercial-capable language model, including a free-to-use educational product?
5. **Model artifacts:** May the resulting model weights, checkpoints, adapters, and evaluation artifacts be distributed publicly or to downstream users?
6. **Adaptation:** May the data be cleaned, normalized, deduplicated, segmented, translated, paraphrased, or combined with other datasets?
7. **ShareAlike/ND conditions:** Do any ShareAlike or NoDerivatives obligations apply to transformed data, training outputs, or model weights?
8. **Attribution:** What exact attribution, notice, change log, and license-link text must accompany the data or model?
9. **Privacy and consent:** Does the corpus contain personal data, private messages, user submissions, or speaker information? What consent and deletion/withdrawal process applies?
10. **Immutable version:** What exact dataset revision, snapshot date, file list, and checksum should be used?

## Copy-ready request

Subject: Rights and provenance clarification for Rahat AI Azerbaijani educational language model

Hello,

We are evaluating your Azerbaijani dataset for a language and educational-assistant project called Rahat AI. Before accessing or using any records, we need to confirm the rights and provenance of the dataset.

Could you please confirm:
- whether the published license applies to all underlying text records, or only to the dataset packaging/annotations;
- whether every upstream source has a documented license or written permission that allows commercial use and adaptation;
- whether the data may be used for pretraining, fine-tuning, distillation, and evaluation of a language model;
- whether resulting model weights, checkpoints, or adapters may be distributed to users or publicly;
- whether any ShareAlike, NoDerivatives, non-commercial, attribution, or other conditions apply to model training or outputs;
- whether personal data or private user conversations are present, and what consent/withdrawal process governs them;
- the exact immutable revision and checksum of the dataset to which your answers apply.

Our preference is to use only material with clearly documented rights for commercial-compatible model training and downstream model distribution. If only a subset of records has suitable permissions, a source-level mapping or a separately licensed export would be very helpful.

We will not ingest or train on the dataset until these points are resolved.

Thank you.

Rahat Öyrən / Rahat AI team

## Internal handling

- Save the reply as a rights-evidence artifact with date and sender identity.
- Link it to the exact dataset revision and source IDs in the source register.
- Have legal review classify the response; do not mark rights_approved based only on informal wording.
- Keep all records rights_pending until the permission scope is unambiguous and documented.
- Re-check rights if the dataset revision, upstream source mix, or model distribution plan changes.
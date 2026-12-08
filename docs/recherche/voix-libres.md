# Voix libres : Kyutai Pocket TTS (recherche du 08/12/2026)

Objectif : savoir si Pocket TTS (TTS open source, CPU) peut remplacer une voix payante pour Griboard, en français et en usage commercial.
Les numéros entre crochets renvoient aux sources en bas de page. « Non vérifié » = pas trouvé dans une source officielle.

## 1. Licences

**Code** : MIT [1][2]. Paquet PyPI `pocket-tts`, version 4.0.1 [3].

**Poids** (dépôts Hugging Face) [4][5] :
- `kyutai/pocket-tts` : CC-BY 4.0, **gated** (accès après acceptation des conditions et connexion `hf auth login`). C'est la seule version qui permet le **clonage** depuis un fichier audio [4][6].
- `kyutai/pocket-tts-without-voice-cloning` : CC-BY 4.0, **non gated**. Mêmes modèles, mais seulement avec les voix prédéfinies (embeddings précalculés) [5][6]. Si le dépôt gated n'est pas accessible, le code bascule tout seul sur celui-ci, et `get_state_for_audio_prompt("fichier.wav")` lève une erreur [6].
- Langues des deux dépôts : en, fr, de, pt, it, es (+ nl dans le code) [4][5][6].
- Modèle **français** : `french` (6 couches, fichier de 219 Mo) et `french_24l` (24 couches, 672 Mo, « bigger models, not distilled yet and here only as preview ») [7][8]. Les deux sont en CC-BY 4.0.
  - Paramètres : le README annonce « 100M parameters » [1]. Pour `french_24l`, aucun chiffre officiel. **Estimation** : l'écart de 18 couches (d_model 1024) ≈ 226 M paramètres pour 453 Mo, soit 2 octets/paramètre, ce qui donne ~110 M pour `french` et **~336 M pour `french_24l`** [7][8]. Cela recoupe le « ~300M » cité, mais reste **non vérifié** officiellement.
- Conditions d'accès (gated) : interdiction de cloner ou d'imiter une voix **sans consentement explicite et légal**, de présenter l'audio comme un enregistrement réel, etc. Le formulaire demande l'entreprise et l'usage (Work/Studies/Fun) [4]. Le README reprend ce même « Prohibited use » [1].
- CC-BY 4.0 oblige à **créditer** Kyutai (mention dans l'app, par exemple dans les mentions légales).

**Voix prédéfinies** : 27 noms dans le code (26 dans le README, plus `daan` pour le néerlandais) [1][9]. Licences d'après la fiche `kyutai/tts-voices` [10] :

| Voix | Origine | Licence | Commercial |
|---|---|---|---|
| alba | alba-mackenna/casual.wav (doublage, Alba MacKenna) | CC BY 4.0 | oui, avec attribution |
| anna, vera, fantine, charles, paul, eponine, azelma, george, mary, jane, michael, eve | VCTK (p228, p229, p244, p254, p259, p262, p303, p315, p333, p339, p360, p361) | CC BY 4.0 | oui, avec attribution |
| bill_boerst, caro_davy, peter_yearsley, stuart_bell | voice-zero (LibriVox) | CC0 | oui |
| javert, marius | voice-donations (Butter.wav, Selfie.wav) | CC0 | oui |
| **estelle (fr)** | unmute-prod-website/developpeuse-3.wav, « our own recordings » de Kyutai | **CC0** | **oui** |
| cosette | Expresso | CC BY-NC 4.0 | **non** |
| jean | EARS (p010) | CC BY-NC 4.0 | **non** |
| giovanni (it), lola (es) | Common Voice (fichiers `common_voice_*-enhanced-v2.mp3`) [1][9] | CC0 si c'est bien Common Voice, mais la licence n'est pas écrite par Kyutai : **non vérifié** | probable |
| juergen (de), rafael (pt) | fichiers déposés dans `kyutai/pocket-tts` [9] | **non indiquée : non vérifié** | à éviter |
| daan (nl) | `cml_tts_nl_*.flac` [9], donc CML-TTS (CC BY 4.0 [11]) | déduit du nom de fichier : **non vérifié** | probable |

## 2. Voix françaises disponibles

- **estelle** est la seule voix prédéfinie française. C'est la voix par défaut du modèle `french` [6][9][12]. Elle vient d'un enregistrement de Kyutai (`developpeuse-3.wav`), que Kyutai déclare utilisable en **CC0** [10]. **Elle est donc française et utilisable commercialement**, sans clonage ni dépôt gated.
- Les 27 embeddings existent aussi pour le modèle `french` (`languages/french/embeddings/*.safetensors`) [5]. On peut donc faire parler français aux voix anglaises CC0 ou CC-BY (marius, javert, alba…), mais avec un accent probablement étranger (**non testé**).
- **Histoire (08/12/2026)** : la voix clonée `pocket-cml-fr` (un lecteur de CML-TTS, essayée dans SV1) a été **retirée** dans SV1b : note basse à l'écoute à l'aveugle (2,8/5 contre 4/5 pour Estelle), et les conditions de Kyutai interdisent de cloner une voix sans le consentement explicite de la personne, ce que la licence du corpus ne prouve pas. Estelle reste la seule voix Pocket du registre. La liste ci-dessous est gardée pour mémoire.
- Autres voix françaises par clonage (dépôt gated requis, consentement couvert par la licence du jeu de données) :
  - `kyutai/tts-voices/cml-tts/fr/` : extraits du corpus CML-TTS, **CC BY 4.0**, avec des versions nettoyées `*_enhanced.wav` [10][11]. C'est le candidat le plus simple.
  - **SIWIS French Speech Synthesis Database** (Univ. Edinburgh, une comédienne professionnelle, plus de 10 h) : métadonnées « CC-BY / Attribution 4.0 » [13].
  - Common Voice FR : CC0, mais la qualité des enregistrements est inégale (licence non relue ici : **non vérifié** dans cette session).
  - Les autres fichiers CC0 de `unmute-prod-website` (enregistrements Kyutai) : à écouter pour en repérer d'autres en français [10].
- **À exclure** : `unmute-prod-website/ex04_narration_longform_00001.wav` (Expresso, NC), tout `expresso/` et `ears/` (NC). `degaulle-2.wav` a un statut incertain : Kyutai le suppose seulement « public domain » [10].

## 3. Temps de chaque mot (karaoké)

- **Pas natif** : ni l'API ni le code (`tts_model.py`) ne renvoient de temps par mot [6][14]. Le README cite un fork communautaire, `dpm63/pocket-tts-timestamped`, « adds support for word-level timestamps » [1] (non officiel, licence non vérifiée).
- Repère utile : le modèle produit des trames de **80 ms** (12,5 Hz) [7][15]. Le flux sort donc par blocs, sans alignement aux mots.
- Obtenir les temps localement (alignement forcé, *forced alignment*, du texte connu sur l'audio produit) :
  - **faster-whisper** (`word_timestamps=True`) : MIT [16]. Il retranscrit au lieu d'aligner, donc il faut recaler ses mots sur notre texte.
  - **whisper-timestamped** : **AGPL-3.0** [16], à éviter pour un service fermé.
  - **WhisperX** (wav2vec2) : BSD-2-Clause [16]. Les licences des modèles d'alignement sont à vérifier une par une.
  - **torchaudio `MMS_FA`** : code BSD, mais poids MMS en **CC-BY-NC 4.0** [17]. Pas d'usage commercial.
  - Kyutai fait lui-même son alignement d'entraînement avec wav2vec2 CTC (`scripts/align_data.py`, dépendances de dev) [2].
- **Solution de repli** : répartir la durée de chaque segment audio entre les mots, au prorata des caractères. Les ponctuations peuvent compter comme des pauses fixes. Comme on génère phrase par phrase, l'erreur reste bornée à la phrase. Pas de modèle en plus, pas de coût.

## 4. Vitesse

Chiffres officiels [1][4] :
- ~**200 ms** jusqu'au premier bloc audio, ~**6× le temps réel** sur le CPU d'un MacBook Air M4, « uses only **2 CPU cores** ».
- VM cloud x86 à **4 vCPU** : RTF ~**2,3 à 2,5×** sur CPU, contre ~6,28× sur GPU T4.
- Option `quantize=True` (int8, CPU seulement) : « reduce memory usage and increase speed » [1][15]. Aucun chiffre donné.
- `french_24l` est annoncé « plus lent » [1][15], sans chiffre.
- **Mémoire** : aucun chiffre officiel (**non vérifié**). Ordre de grandeur déduit : 219 Mo de poids (`french`), mais la config déclare `dtype: float32`, donc environ 0,45 Go une fois chargés, plus PyTorch. On peut prévoir **~1 Go par instance** (estimation).
- **Streaming** : oui, avec `generate_audio_stream(...)` [6][14]. Le serveur `pocket-tts serve` garde le modèle en mémoire [1].
- **Contrainte** : `generate_audio` et `generate_audio_stream` ne sont « NOT thread-safe; separate model instances should be used for concurrent generation » [6]. Il faut donc une instance (≈ 1 Go, 2 cœurs) par flux simultané.

**Estimation pour un VPS de 4 à 8 cœurs** (non mesurée, déduite des chiffres ci-dessus) :
- Si 4 vCPU x86 donnent ~2,4× le temps réel, la capacité totale est d'environ 2,4 secondes d'audio par seconde.
- Cela fait **~2 flux en temps réel sur 4 vCPU** et **~4 à 5 sur 8 vCPU** (2 cœurs par instance). L'int8 pourrait gagner un peu (non chiffré).
- Comme une leçon alterne parole et silences (l'élève cherche, l'élève lit), le nombre d'élèves connectés en même temps peut être 2 à 4 fois plus grand. Seule une mesure sur le VPS cible le dira.

## 5. API Python exacte

Installation [1][3] :
```powershell
pip install pocket-tts                      # Windows/macOS: CPU torch by default
pip install "pocket-tts[audio]"             # extra: soundfile ; "[quantize]" = torchao (needs torch>=2.11)
# Linux/Docker (avoid ~3 GB of CUDA wheels):
pip install pocket-tts --extra-index-url https://download.pytorch.org/whl/cpu
```
Prérequis : Python **3.10 à 3.14**, **torch ≥ 2.5** [1][2].

Taille du téléchargement :
- Poids `french` : 219 Mo. `french_24l` : 672 Mo. Tokenizer : ~0,25 Mo [5][7][8].
- torch CPU : ~200 Mo, contre ~3 Go avec CUDA [1].
- Cache : `~/.cache/pocket_tts` et le cache Hugging Face [9].

Appels (signatures relevées dans `tts_model.py`) [6][14] :
```python
from pocket_tts import TTSModel, export_model_state
import scipy.io.wavfile

# load_model(language=None, config=None, temp=None, sampler_decode_steps=1, noise_clamp=None,
#            eos_threshold=None, quantize=False, checkpoint=None, lsd_decode_steps=None) -> TTSModel
model = TTSModel.load_model(language="french")        # or "french_24l"; default "english"

# get_state_for_audio_prompt(audio_conditioning: Path|str|Tensor, truncate=False) -> ModelState
voice = model.get_state_for_audio_prompt("estelle")             # predefined name (no gated repo needed)
# voice = model.get_state_for_audio_prompt("./voix.wav")        # cloning: requires gated repo access
# voice = model.get_state_for_audio_prompt("hf://kyutai/tts-voices/cml-tts/fr/<file>.wav")
export_model_state(voice, "./voix.safetensors")                 # fast reload later via the same call

# generate_audio(model_state, text_to_generate, max_tokens=None, frames_after_eos=None,
#                copy_state=True, teacher_force_previous_chunk=False) -> torch.Tensor (1D PCM)
audio = model.generate_audio(voice, "Bonjour, on commence par la dérivée.")
scipy.io.wavfile.write("out.wav", model.sample_rate, audio.numpy())   # sample_rate == 24000

# generate_audio_stream(..., stop: threading.Event|None = None, ...) -> Iterator[Tensor [samples]]
for chunk in model.generate_audio_stream(voice, "Texte long..."):
    ...
```
- Fréquence : **24 kHz**, mono. Le WAV écrit par la CLI est en PCM 16 bits [7][15].
- La docstring indique la forme `[channels, samples]`, mais le README et la doc de l'API disent « 1D » [1][6][14]. On s'en tient au 1D (à confirmer au premier essai).
- `load_model()` et `get_state_for_audio_prompt()` sont lents : il faut les garder en mémoire [1].
- **Piège pour les maths** : la config française **remplace `:` par `,`** et **supprime `( ) [ ] « » "`** [7]. Il faut écrire les formules en toutes lettres avant la synthèse.
- Pas de pauses insérables dans le texte (« Unsupported features ») [1].

CLI [1][15] :
```powershell
pocket-tts generate --language french --voice estelle --text "Bonjour" --output-path out.wav
pocket-tts serve            # http://localhost:8000
pocket-tts export-voice     # audio -> .safetensors
```
Il existe aussi des binaires Rust autonomes, sans Python, pour CPU AVX2 [1].

## Sources (lues le 08/12/2026)
1. README du dépôt : https://github.com/kyutai-labs/pocket-tts (raw : https://raw.githubusercontent.com/kyutai-labs/pocket-tts/main/README.md)
2. Licence et pyproject : https://github.com/kyutai-labs/pocket-tts/blob/main/LICENSE, https://github.com/kyutai-labs/pocket-tts/blob/main/pyproject.toml
3. PyPI : https://pypi.org/project/pocket-tts (JSON : https://pypi.org/pypi/pocket-tts/json)
4. Fiche du modèle gated : https://huggingface.co/kyutai/pocket-tts (+ API https://huggingface.co/api/models/kyutai/pocket-tts)
5. Dépôt sans clonage : https://huggingface.co/kyutai/pocket-tts-without-voice-cloning (arborescence `languages/`)
6. Code : https://github.com/kyutai-labs/pocket-tts/blob/main/pocket_tts/models/tts_model.py
7. Config FR : https://github.com/kyutai-labs/pocket-tts/blob/main/pocket_tts/config/french.yaml
8. Config FR 24 couches : https://github.com/kyutai-labs/pocket-tts/blob/main/pocket_tts/config/french_24l.yaml
9. Voix prédéfinies : https://github.com/kyutai-labs/pocket-tts/blob/main/pocket_tts/utils/utils.py
10. Licences des voix : https://huggingface.co/kyutai/tts-voices (README)
11. CML-TTS : https://openslr.org/146/ (« CC-BY 4.0 license »)
12. Voix par défaut : https://github.com/kyutai-labs/pocket-tts/blob/main/pocket_tts/default_parameters.py
13. SIWIS : https://datashare.ed.ac.uk/handle/10283/2353 (DOI 10.7488/ds/1705)
14. Doc API Python : https://kyutai-labs.github.io/pocket-tts/API%20Reference/python-api/
15. Doc CLI generate : https://kyutai-labs.github.io/pocket-tts/CLI%20Commands/generate/
16. Licences GitHub (API) : linto-ai/whisper-timestamped (AGPL-3.0), SYSTRAN/faster-whisper (MIT), m-bain/whisperX (BSD-2-Clause)
17. torchaudio MMS_FA : https://docs.pytorch.org/audio/stable/generated/torchaudio.pipelines.MMS_FA.html

Billet de blog https://kyutai.org/blog/2026-01-13-pocket-tts : page non lisible (rendu JS), donc non utilisée.

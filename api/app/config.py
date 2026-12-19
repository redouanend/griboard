"""Application settings, read from the environment and from `.env`."""

from functools import lru_cache
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # `.env` at the repo root (docker compose, local runs from api/) or in api/.
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # B0f: "production" says it is the public site (as does a PUBLIC_URL in https on a real
    # domain, see `production` below): the simulated providers are then refused at startup
    env: str = ""

    # Database (postgresql+psycopg://user:pass@host:5432/db)
    database_url: str = ""

    # Provider API keys (empty: only the fake providers can run)
    anthropic_api_key: str = ""
    openrouter_api_key: str = ""
    gemini_api_key: str = ""
    # S11 voices: Google Cloud Text-to-Speech (key restricted to that API), Speechify, Inworld
    # (Inworld: the Base64 credential copied from its portal, used as is)
    google_tts_api_key: str = ""
    speechify_api_key: str = ""
    inworld_api_key: str = ""
    mistral_api_key: str = ""  # S12: Voxtral, fallback of the microphone (STT_PROVIDER=mistral)
    soniox_api_key: str = ""  # STT1: Soniox in a stream (STT_PROVIDER=soniox)

    # Provider selection: "fake" until the real adapters land (S08, S11)
    llm_provider: str = "fake"
    tts_provider: str = "fake"
    stt_provider: str = "fake"

    # Call limits, applied to every provider call (see app/providers/limits.py)
    llm_max_concurrency: int = 4
    tts_max_concurrency: int = 4
    stt_max_concurrency: int = 4
    # S13t: Gemini Live (Gribou answers live): exchanges in flight, model, cap of one exchange.
    # S13u: dropped from the lesson (too robotic); `/live` is mounted only when LIVE_ENABLED=true.
    live_enabled: bool = False
    live_max_concurrency: int = 4
    live_model: str = "gemini-4-live"
    live_max_s: float = 60.0
    provider_timeout_s: float = 60.0
    provider_max_retries: int = 3
    provider_backoff_base_s: float = 0.5
    provider_backoff_max_s: float = 20.0
    # Wait for the first streamed chunk (a model may think before writing); then the
    # per-chunk limit is provider_timeout_s. One retry on a timeout before the first chunk.
    llm_first_chunk_timeout_s: float = 120.0

    # Rate limits per minute, respected by our server (0: no limit). Anthropic: organisation
    # limits read on 29/11/2026 (shared with Carrieretudes); `*_share` is the part reserved
    # for Griboard (0 to 1).
    anthropic_rpm: int = 4000
    anthropic_itpm: int = 2_000_000
    anthropic_otpm: int = 400_000
    anthropic_share: float = 0.5
    gemini_rpm: int = 0
    openrouter_rpm: int = 0

    # Endpoints (OpenRouter EU route: https://eu.openrouter.ai/api/v1, Business plan)
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    google_tts_base_url: str = "https://texttospeech.googleapis.com"
    speechify_base_url: str = "https://api.speechify.ai"
    mistral_base_url: str = "https://api.mistral.ai"
    inworld_base_url: str = "https://api.inworld.ai"
    # STT1: recognition in a stream (STT_PROVIDER=soniox | mistral-flux). The browser opens the
    # WebSocket itself with a temporary token given by our API (never the key).
    soniox_base_url: str = "https://api.soniox.com"
    soniox_ws_url: str = "wss://stt-rt.soniox.com/transcribe-websocket"
    soniox_model: str = "stt-rt-v6"
    mistral_flux_model: str = "voxtral-mini-transcribe-realtime-3"
    # silence after the speech before the provider says the student stopped (Soniox
    # `max_endpoint_delay_ms`, 500 to 3000; Voxtral `turn_detection.min_silence_ms`)
    stt_flux_fin_ms: int = 500
    # Voxtral Realtime `target_streaming_delay_ms` (80 to 1200, multiple of 80)
    stt_flux_delai_ms: int = 240
    # SV1: Pocket TTS (Kyutai, open source, on our CPU; `uv sync --extra voix-libres`): the
    # language of the model loaded ("french", or "french_24l": 24 layers, slower preview)
    pocket_tts_langue: str = "french"
    # SV1b: level of the Pocket voices, RMS of the speech in dBFS (the model speaks lower than
    # Speechify); the peak never goes above -1 dBFS. 0 or more: level left as the model gives it
    pocket_tts_niveau_db: float = -20.0
    # SV1b: backup voice (registry name, `pocket-estelle`) that says again a sentence whose
    # voice failed at the provider (retries exhausted, timeout). Empty: no backup. Used only
    # when its provider can run here (Pocket: the optional dependency `voix-libres`)
    voix_secours: str = ""
    # SV3: the backup voices tried in order, comma separated: registry names, or a set of the
    # tutors' voices (`inworld`: each tutor's `voix_inworld` of tuteurs.toml), e.g.
    # « inworld,pocket-estelle ». VOIX_FOURNISSEURS_COUPES: providers left out of the chain
    # (no credit, e.g. « speechify »): a tutor whose voice is there is said by the first
    # backup voice from the start (no failing call per sentence)
    voix_fournisseurs_coupes: str = ""

    # Voice registry (empty: api/config/voix.toml) and voice samples folder (empty: the repo's
    # docs/recette/voix; docker compose: /docs/recette/voix)
    voices_file: str = ""
    voix_dir: str = ""
    # S11c, voice of the lessons: the voice by default (registry name; S11d: the tutor's),
    # its cache folder (empty: api/voix-cache; docker compose: a volume), and the pause after
    # a said beat (s, at 1x, sent to the player)
    voix_lecon: str = "speechify-romain"
    voix_cache_dir: str = ""
    # P2 (feedback 92): every sentence cached at this integrated loudness (LUFS, true peak
    # -1.5 dBTP, ffmpeg loudnorm in two passes); 0: kept as the provider said it
    voix_sonie_lufs: float = -16.0
    voix_pause_s: float = 0.6  # S11f: pause after a said beat (was 0.3)
    voix_pause_etape_s: float = 1.2  # S11f: longer pause at the end of a step
    # SN1: the pause after a beat follows the meaning: short between two linked ideas, longer
    # after a definition, longest before a result or a question (voix_pause_s: the others)
    voix_pause_liee_s: float = 0.3
    voix_pause_definition_s: float = 0.5
    voix_pause_avant_s: float = 0.7
    # SN1: consecutive beats of a step said in one call (2 to 4 sentences), off by default
    voix_groupes: bool = False
    # SV5: the providers whose voice of a lesson is said in pieces, played as they come
    # (comma separated, e.g. « gemini »); empty: every sentence whole before it plays
    voix_flux: str = ""
    # S11d, the tutors: registry (empty: api/config/tuteurs.toml) and the tutor by default
    # (empty: `defaut` of the registry)
    tuteurs_file: str = ""
    tuteur_defaut: str = ""
    # 11/12: one voice (registry name) for every tutor, replacing their own while the paid
    # provider has no credit (e.g. `pocket-estelle`, free). Empty: each tutor's voice.
    # SV3: or a set of the tutors' voices (`inworld`: each tutor's `voix_inworld`)
    voix_tuteurs: str = ""
    # S12b: Gribou's voice (a name of config/voix.toml; empty: `[gribou] voix` of tuteurs.toml)
    gribou_voix: str = ""
    # Default budget of `cli voix echantillons`, in dollars
    voice_samples_budget_usd: float = 2.0

    # Model registry (empty: api/config/modeles.toml) and roles, by short name
    models_file: str = ""
    role_scenario: str = "haiku"
    role_escalade: str = "sonnet-bas"  # S08o: low effort, cheaper and sooner
    role_echanges: str = "haiku"
    # V2 (parler d'abord): the path of an intervention. "decision" (default): one JSON
    # decision (POST …/intervention, …/flux); "parole": the speech (a) and the actions (b) in
    # parallel (POST …/intervention/parole). Nothing changes until it is switched.
    intervention_mode: str = "decision"
    role_parole: str = "haiku"  # V2 (a): the free speech, streamed
    role_actions: str = "haiku"  # V2 (b): the small JSON of the actions
    # V2: (b) decided again by this model only for a new programme (`replanifier`); empty: none
    role_actions_escalade: str = "sonnet"
    # AG1 (the tutor-agent, docs/recherche/AG0-agent.md § 8): "0" nobody (default), "admin" the
    # accounts of ADMIN_EMAILS, "1" everybody; decided at the start of a lesson, kept to its end
    tuteur_agent: str = "0"
    role_agent: str = "haiku"  # AG1: the model of each turn of the agent
    # D2: a figure too damaged by the last resort (R11) is drawn again by one short call of
    # this model (1 500 tokens at most); empty: the figure goes whole (« sans dessin »)
    role_figure: str = "haiku"
    # Q7 (DECISIONS 13/12 19 h 15): the header and plan of a notion written by this model, in
    # parallel with the start (ROLE_SCENARIO writes step 1 meanwhile); waited for at most
    # PLAN_NOTION_ATTENTE_S from the start's sending, else the plan of ROLE_SCENARIO is kept.
    # Empty: the plan of ROLE_SCENARIO (as before Q7).
    role_plan_notion: str = "sonnet-bas"
    plan_notion_attente_s: float = 10.0
    # S13r: the start of a lesson (header + step 1) without thinking (Haiku): the header came
    # at 16.5 s, after the thinking; off: the model thinks first (adaptive, its effort)
    debut_sans_reflexion: bool = True
    # C4: the start of a lesson. A notion of a long course: the generation starts once its first
    # pages are read (0: the whole notion first), the rest is read meanwhile and given to the
    # next steps (waited for at most LECTURE_SUITE_ATTENTE_S by step 2); the first beat of step 1
    # is validated and sent alone (the board and the voice start on it)
    lecture_premieres_pages: int = 2
    lecture_suite_attente_s: float = 12.0
    # R11 (feedback 75): a notion of a document with a text layer starts on the text the code
    # extracted from its first pages (no model); the model reads the whole part beside it, for
    # the next steps. False: the first pages are read by the model first (C4).
    lecture_texte_brut: bool = True
    lecture_texte_brut_min: int = 300  # characters of text the first pages must hold at least
    premier_temps_seul: bool = True
    # F1: every step (and every mini-step) read in the stream, each beat sent as soon as it is
    # valid; the whole step follows with the same beats. False: each step comes whole.
    temps_en_flux: bool = True
    # F1 (dev, e2e, bench only; refused in production with the simulated providers anyway):
    # the simulated model's latencies (time to the first token, tokens per second; 0: none)
    simule_ttft_s: float = 0.0
    simule_tokens_s: float = 0.0
    # MOB2 (trial of 19/12): step 2 written as soon as step 1 is (during the opening), not
    # when step 1 starts playing; false: asked by the site only, as before
    suite_des_etape1: bool = True
    # MOB2 (dev, measures only): the fake voice takes this many seconds per synthesis (0: none)
    simule_tts_s: float = 0.0
    # S12: exchanges of a lesson (answers judged, raised hands) before « je continue la leçon »
    echanges_max: int = 30
    # S09: the reading of a photo / PDF (ROLE_ESCALADE reads again on a doubt), and its limits
    role_lecture: str = "haiku"
    entree_pages_max: int = 10  # S13k: pages of a PDF sent as an image (every text is read)
    entree_pages_demande: int = 40  # S13k: a longer PDF: the student says which pages
    entree_taille_max_mo: int = 20
    # S10: Word / slides / text / web pages (40 000 characters, 30 slides: app/entree/office.py)
    # and YouTube videos, read by ROLE_VIDEO (Gemini) at low resolution and few frames
    role_video: str = "gemini-flash"
    video_duree_max_min: int = 60
    video_fps: float = 0.15
    video_resolution: str = "MEDIA_RESOLUTION_LOW"
    lien_video_forfait_min: int = 5  # S10b: minutes of the student's time per video read
    lien_texte_forfait_min: int = 0  # S10b: ...per text (page, document by link, file)
    lien_media_max_mo: int = 200  # S10b: a video or audio file given by its link
    lien_media_dir: str = ""  # S10b: where it waits while read ("": the temp folder)
    video_cache_dir: str = "video-cache"
    # S10c: with a way to contact us (Wikimedia refuses a User-Agent without one)
    web_user_agent: str = (
        "Griboard/1.0 (+https://griboard.ai; contact@griboard.ai) lecture de cours"
    )
    youtube_api_key: str = ""  # optional: the duration from the YouTube Data API
    # When the escalation model takes over: "reprises" (after the repairs of the first
    # model), "premiere_erreur" (at the first invalid draft) or "non" (no cascade)
    cascade_mode: str = "reprises"
    # Generation mode (S08c): "simple" (ROLE_SCENARIO alone), "cascade" (ROLE_SCENARIO then
    # ROLE_ESCALADE, see CASCADE_MODE) or "duo" (ROLE_ARCHITECTE plans, ROLE_EXECUTANT writes)
    generation_mode: str = "cascade"
    role_architecte: str = "sonnet"
    role_executant: str = "haiku"
    duo_strategie: str = "etapes"  # "etapes" or "bloc"
    # G1: repairs of the main model (with the precise errors) before the escalation model
    max_reprises: int = 3
    # Concurrent lesson generations per student
    generations_per_student: int = 1
    # Default budget of `cli comparer`, in dollars
    comparison_budget_usd: float = 15.0

    # Acceptance scenarios served on /scenario/recette/{nn} (empty: docs/recette/scenarios of
    # the repo; in docker compose, ./docs/recette is mounted at /docs/recette)
    recette_dir: str = ""

    # B0a, accounts. The address the student sees (links of the e-mails, return of Google):
    # the web origin, which forwards /api/* to this API (Next in dev, Caddy in production)
    public_url: str = "http://localhost:3000"
    # Google sign-in (OAuth 2.0, code + PKCE): "fake" (no call to Google: tests, e2e) or
    # "google". The return address is public_url + GOOGLE_CALLBACK_PATH (one path only)
    google_oauth_provider: str = "fake"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_fake_email: str = "eleve@exemple.fr"  # the account the fake provider signs in
    # Magic links by e-mail: "fake" (kept in memory, nothing sent) or "resend"
    email_provider: str = "fake"
    resend_api_key: str = ""
    resend_base_url: str = "https://api.resend.com"
    email_from: str = "Griboard <no-reply@griboard.fr>"
    email_max_concurrency: int = 4
    oauth_max_concurrency: int = 4
    # Session cookie: lifetime, `Secure` (false only for a plain-http test host)
    session_days: int = 30
    cookie_secure: bool = True
    magic_link_minutes: int = 15
    magic_links_per_hour: int = 5  # per e-mail address
    # Tests / e2e on SQLite only: create the tables at startup instead of the migrations
    db_create_all: bool = False
    # R20, e2e only: POST /generation/essai/redemarrage simulates a restart (never in production)
    essai_redemarrage: bool = False

    # B0b, the minutes of lesson (counted by the server, brought back to the speed 1x)
    # B0e (DECISIONS 09/12 22 h 15): an account from the first click, no lesson without one
    temps_sans_compte_min: float = 0.0  # without an account, per browser
    temps_offert_min: float = 30.0  # free: offered once (the trial)...
    temps_semaine_min: float = 10.0  # ...then this many per week (Monday 0 h, Paris; T1: 10)
    minutes_par_lecon: float = 8.0  # « il te reste environ N leçons »
    # B0f: debited by the server when a lesson starts (the reports, then the time the server
    # served it, take over from there: a lesson without reports is still counted)
    temps_depart_min: float = 1.0
    # C1 (review M5): a step shown without its voice counts the duration of its plan item (a
    # number written by the model), this many seconds at most
    etape_sans_voix_max_s: float = 120.0
    # Social bonus: 20 min once, on declaration (rules of Meta and TikTok to check: off)
    bonus_reseaux: bool = False
    bonus_reseaux_min: float = 20.0
    bonus_instagram_url: str = ""
    bonus_tiktok_url: str = ""
    # Guards. A daily spending cap (US dollars, the cost journaled in llm_calls + tts_calls,
    # day of Europe/Paris; 0: none): beyond it, free students cannot start a lesson
    plafond_jour_usd: float = 20.0
    # Comma-separated e-mails that may open /admin
    admin_emails: str = ""
    # B0h, /admin: the margin per student. Revenue (euros) minus the refunds, the Stripe fees
    # (a European card: ADMIN_STRIPE_POURCENT % + ADMIN_STRIPE_FIXE_CENTS per payment), the
    # social contributions (micro-entreprise, share of the revenue) and the cost of the models
    # and voices (US dollars, turned into euros at ADMIN_EUR_PAR_USD)
    admin_eur_par_usd: float = 0.94
    admin_cotisations: float = 0.278
    admin_stripe_pourcent: float = 1.5
    admin_stripe_fixe_cents: int = 25
    # P1/D4: the share of the steps escalated (percent) above which /admin warns
    alerte_escalade_pourcent: float = 12
    # Limits per hour, per account (its session) and per IP address
    limite_demarrages_compte: int = 12
    limite_demarrages_ip: int = 30
    limite_interventions_compte: int = 150
    limite_interventions_ip: int = 400
    limite_voix_compte: int = 300
    limite_voix_ip: int = 800
    limite_lectures_compte: int = 20
    limite_lectures_ip: int = 60
    limite_liens_ip: int = 10  # magic links asked (/auth/email)
    # SEC2 (review SEC1, point 16): POST /scenario/preparer (layout only, no model, but CPU):
    # the site asks it at each change of a lesson (each beat received) and on the public replays,
    # so the limits are wide; a call longer than PREPARER_LENT_S seconds is logged
    limite_preparations_compte: int = 1200
    limite_preparations_ip: int = 5000
    preparer_lent_s: float = 2.0
    # B0g (review B0, I4, I5): all addresses together, the magic links an hour (the e-mail
    # quota is shared with Carrieretudes) and the trials (offered minutes) in 24 hours; 0: none.
    # C1 (review of the night, I6): off by default (three addresses blocked everyone): the caps
    # are per e-mail address (MAGIC_LINKS_PER_HOUR, one trial per address) and per IP address
    # (LIMITE_LIENS_IP an hour, ESSAIS_PAR_IP_JOUR trials in 24 hours)
    # V1 (DECISIONS 10/12 17 h 50, « pas de comptes gratuits à l'infini »): the magic links of
    # all addresses together capped again (the Resend quota shared with Carrieretudes; an
    # e-mail to ALERTE_EMAIL / ADMIN_EMAILS at 80 %, once an hour), and at most
    # COMPTES_PAR_IP_JOUR new free accounts (offered minutes) per IP address in 24 hours
    liens_par_heure: int = 30
    essais_par_jour: int = 0
    comptes_par_ip_jour: int = 10  # D2: a class often goes out through one IP address
    # B0g (DECISIONS 09/12 23 h 35): an account without any visit for this many days is erased,
    # after an e-mail sent INACTIFS_PREAVIS_JOURS before (a daily task of the API; 0: off)
    inactifs_jours: int = 1095
    inactifs_preavis_jours: int = 30
    # A2 (Redouane, 15/12 22 h 45): two reminders by e-mail, on by default (1; 0 stops them
    # all): « Tes minutes sont revenues » on Monday after RAPPEL_ABSENCE_JOURS days without a
    # visit, « Reprends où tu t'étais arrêté » RAPPEL_REPRENDRE_JOURS days after a lesson left
    # in the middle. RAPPELS_CLE signs the unsubscribe links (a long random secret; empty:
    # no reminder is sent, except with the fake e-mail provider of the tests and the e2e)
    rappels: int = 1
    rappel_reprendre_jours: int = 3
    rappel_absence_jours: int = 7
    rappels_cle: str = ""
    # Behind a proxy (Caddy): the client's address is the last one of X-Forwarded-For
    ip_depuis_proxy: bool = False

    # B0c, payment (Stripe, test mode until the launch). "fake" (no call to Stripe: tests, e2e;
    # a simulated Checkout on this API) or "stripe". Prices are found by their lookup key
    # (griboard_<offre>_<periode>), the minutes in the metadata of their product
    stripe_provider: str = "fake"
    # B0h: the grid of the offers (prices, minutes), in ONE place (app/grille.py): its default
    # values, or this JSON over them, e.g. {"plus_mensuel": {"cents": 1499, "minutes": 420}}. The
    # minutes credited stay those of the metadata of the Stripe products
    grille: str = ""
    stripe_secret_key: str = ""
    stripe_publishable_key: str = ""  # not used by the hosted Checkout; kept for the launch
    stripe_webhook_secret: str = ""
    payments_max_concurrency: int = 4
    # B0f (DECISIONS 09/12 22 h 30): a subscription stays active this long after the end of its
    # period while the renewal is paid (not after a failed payment, a cancellation, a refund)
    delai_grace_h: float = 24.0

    # B0d, journal of the errors (app/erreurs.py): JSON lines (empty: none; the production image
    # sets /data/journal/erreurs.jsonl) and an e-mail alert when ALERTE_SEUIL errors happen
    # within ALERTE_FENETRE_MIN minutes (0: no alert), then none for ALERTE_PAUSE_MIN minutes.
    # To ALERTE_EMAIL (comma-separated; empty: ADMIN_EMAILS), through EMAIL_PROVIDER
    erreurs_fichier: str = ""
    alerte_email: str = ""
    alerte_seuil: int = 20
    alerte_fenetre_min: float = 10.0
    alerte_pause_min: float = 60.0
    # B0e, the legal pages (/mentions-legales, /cgu, /cgv, /confidentialite, read by GET /legal):
    # the publisher (individual entrepreneur), the contact, the consumer mediator of Carrieretudes
    legal_editeur: str = ""  # the name of the individual entrepreneur
    legal_siren: str = "131 805 814"
    legal_adresse: str = ""
    legal_contact: str = "contact@griboard.fr"
    legal_mediateur_nom: str = ""
    legal_mediateur_coordonnees: str = ""  # address and website of the mediator
    legal_hebergement: str = "Londres (Royaume-Uni)"  # where the OVH server stands
    # « Signaler un problème »: reports per hour and per account
    signalements_par_heure: int = 5
    # BETA1: the « Remarque » button of the lesson (1 during the beta, 0 at the paid opening;
    # read by the site at each lesson through GET /beta, no rebuild), remarks per hour and per
    # account, one recap a day to ADMIN_EMAILS when there were some
    beta_remarques: bool = True
    remarques_par_heure: int = 60


# B0f: names that are never a public site (RFC 2606 / 6761): the tests and the smoke test
_NOT_PUBLIC = (".test", ".example", ".invalid", ".localhost", ".local")


def production(settings: Settings) -> bool:
    """The public site: ENV=production, or PUBLIC_URL in https on a real domain."""
    if settings.env.strip().lower() == "production":
        return True
    url = urlsplit(settings.public_url.strip())
    host = (url.hostname or "").lower()
    if url.scheme != "https" or not host:
        return False
    if host in ("localhost", "127.0.0.1", "::1") or host.endswith(_NOT_PUBLIC):
        return False
    return host not in {x[1:] for x in _NOT_PUBLIC}


@lru_cache
def get_settings() -> Settings:
    return Settings()

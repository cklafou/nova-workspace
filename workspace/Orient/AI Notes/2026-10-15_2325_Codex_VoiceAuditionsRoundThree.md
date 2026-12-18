<!-- @nova: Record the G/H-focused third voice audition round, delivered shortlist and limits of its automated checks. -->
# Nova voice auditions - round three
**Summary:** Narrowed toward G's consistent, coherent delivery and H's tomboyish authoritative character. Three candidates J-L delivered; I was omitted after screening. No live voice selection or integration.

## Did
- Added `workspace/nova_body/nova_voice/voices/auditions/2026-10-15_round3/`: feedback/recipe, J-L audio and originals, provenance, checks, README and Listen.html linking to prior G/H.
- Preserved A-H unchanged, verified by saved hashes.
- Removed explicit sentence-by-sentence shifts from reassurance to excitement to teasing. These were a possible contributor to the unwanted mood swings, not a proven cause. Directions now ask for consistent warm, alert engagement, natural phrasing and relaxed authority. Removed deep/low/alto directives. Kept the same words but smoothed punctuation and the exclamation on Nice.
- Used the existing model/environment. Reused G/H random seeds as experimental starting points; this is original voice design, not literal audio blending or identity-preserving cloning.
- Updated the packager to accept a complete shortlist of any size and optional recipe reference links; lab README records the new round.

## Verified
- Final 24 kHz, 24-bit mono auditions: J AssuredEase 12.72s; K ClearConfidence 12.32s; L EasyAuthority 13.12s. Generated locally on RTX 3090.
- Sample signals finite, peaks below full scale, final hashes match. Local Whisper transcript matches the script for J; K/L differ only in the orthographic All right / Alright form (raw similarity 0.963 retained). After that spelling normalization all delivered words match. These checks do not certify natural enunciation or emotional quality.
- Approximate confident voiced-frame pYIN medians: G reference 219.7 Hz, H 232.7; J 230.1, K 224.8, L 230.1. Central pitch spans J/L about 7.4 semitones, K about 12.8. These are acoustic diagnostics, not proof of stable mood or an improvement in perceived expression.
- I's first two takes were around 280 Hz; a later take reached 246.6 Hz but ASR heard Um right instead of All right. Rather than certify that ambiguous pronunciation, I was excluded from the delivered set. Draft audio/recipes/checks are preserved in the round's ignored Temp folder.
- Listening page points to exactly J/K/L and prior G/H, with no autoplay. Source parses. No human listening or rendered browser playback claimed.
- No Nova startup, live settings, personal records, model installation, paid provider use, microphone or speaker activation.

## Open / next
Cole compares J/K/L against G/H. Emotional coherence, timbre, synthetic artifacts and natural diction remain listening judgments. Once a preferred identity is selected, reference cloning and cross-utterance consistency are separate work; no voice has been chosen automatically.

# Source with CHANNEL_KEYS=<SANATAN|PARV|KAHANI|KHOJ|MUSIC|MAKEOVER>: each key comes from its channel secret
# (e.g. GEMINI_API_KEY_MAKEOVER) and only falls back to the common secret (GEMINI_API_KEY),
# never to another channel's key. Values are GitHub secrets, so the log masks them.
# The owner's common Gemini key stays as the last backup (writer._gemini_keys) when a channel key runs out.
export GEMINI_API_KEY_3="${GEMINI_API_KEY_3:-${GEMINI_API_KEY:-}}"
for k in GEMINI_API_KEY GEMINI_API_KEY_2 SARVAM_API_KEY CF_ACCOUNT_ID CF_API_TOKEN; do
  own="${k}_${CHANNEL_KEYS}"
  if [ -n "${!own:-}" ]; then export "$k=${!own}"; src=channel; else src=common; fi
  echo "$k: ${src} key"
  unset "${k}_SANATAN" "${k}_MAKEOVER" "${k}_KHOJ" "${k}_MUSIC" "${k}_PARV" "${k}_KAHANI"
done
# Free GPU accounts (Kaggle, Hugging Face): the channel's own account is kept as <KEY>_CHANNEL and tried first;
# the common one stays as it is, for when the channel's account is used up (gpu_clip.accounts, hf_clip.tokens).
for k in KAGGLE_USERNAME KAGGLE_API_TOKEN HF_TOKEN; do
  own="${k}_${CHANNEL_KEYS}"
  if [ -n "${!own:-}" ]; then export "${k}_CHANNEL=${!own}"; echo "$k: channel account first"; fi
  unset "${k}_SANATAN" "${k}_MAKEOVER" "${k}_KHOJ" "${k}_MUSIC" "${k}_PARV" "${k}_KAHANI"
done

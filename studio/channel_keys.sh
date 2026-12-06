# Source with CHANNEL_KEYS=<SANATAN|MAKEOVER|KHOJ>: each key comes from its channel secret
# (e.g. GEMINI_API_KEY_MAKEOVER) and only falls back to the common secret (GEMINI_API_KEY),
# never to another channel's key. Values are GitHub secrets, so the log masks them.
for k in GEMINI_API_KEY SARVAM_API_KEY CF_ACCOUNT_ID CF_API_TOKEN; do
  own="${k}_${CHANNEL_KEYS}"
  if [ -n "${!own:-}" ]; then export "$k=${!own}"; src=channel; else src=common; fi
  echo "$k: ${src} key"
  unset "${k}_SANATAN" "${k}_MAKEOVER" "${k}_KHOJ"
done

/* Send keys through KWin's org_kde_kwin_fake_input instead of
 * zwp_virtual_keyboard_v1, which KWin does not offer. */
#ifndef KWIN_INPUT_H
#define KWIN_INPUT_H
#include <stdint.h>
#include "proto/fake-input-client-protocol.h"

void kwin_key(struct org_kde_kwin_fake_input *, uint32_t code, uint32_t state);
void kwin_modifiers(struct org_kde_kwin_fake_input *, uint32_t mods);
void kwin_unicode(struct org_kde_kwin_fake_input *, uint32_t codepoint,
                  uint32_t state);
#endif

#include <linux/input-event-codes.h>
#include <stddef.h>
#include "keyboard.h"
#include "kwin_input.h"

static const struct {
    uint32_t mask, code;
} held_mods[] = {
    {Shift, KEY_LEFTSHIFT}, {Ctrl, KEY_LEFTCTRL},   {Alt, KEY_LEFTALT},
    {Super, KEY_LEFTMETA},  {AltGr, KEY_RIGHTALT},
};
#define NMODS (sizeof(held_mods) / sizeof(held_mods[0]))

static uint32_t held; /* modifier keys currently down in the compositor */

void
kwin_key(struct org_kde_kwin_fake_input *in, uint32_t code, uint32_t state)
{
    if (code == KEY_CAPSLOCK) {
        /* A lock key: each change of state is one full tap. */
        org_kde_kwin_fake_input_keyboard_key(in, code, 1);
        org_kde_kwin_fake_input_keyboard_key(in, code, 0);
        return;
    }
    for (size_t i = 0; i < NMODS; i++) {
        if (held_mods[i].code != code)
            continue;
        if (!!(held & held_mods[i].mask) == !!state)
            return;
        held ^= held_mods[i].mask;
    }
    org_kde_kwin_fake_input_keyboard_key(in, code, state);
}

/* Press or release modifier keys until exactly those in mods are down. */
void
kwin_modifiers(struct org_kde_kwin_fake_input *in, uint32_t mods)
{
    for (size_t i = 0; i < NMODS; i++)
        kwin_key(in, held_mods[i].code, !!(mods & held_mods[i].mask));
}

void
kwin_unicode(struct org_kde_kwin_fake_input *in, uint32_t cp, uint32_t state)
{
    /* X keysym: Latin-1 maps directly, the rest is offset by 0x01000000. */
    org_kde_kwin_fake_input_keyboard_keysym(
        in, cp < 0x100 ? cp : 0x01000000 | cp, state);
}

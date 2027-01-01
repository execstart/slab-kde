"use strict";
// KWin draws a fullscreen window over the panel, so the panel vanishes and comes
// back without animation. This slides a top panel out and in at those moments.
// A dock that dodges windows slides out with it. Plasma also hides that dock, but a
// little later and unseen underneath the fullscreen window. Plasma brings the dock
// back and KWin slides it in, so the panel starts when the dock is shown, with the
// time and curve of KWin's sliding popups.

const DOCK_WAIT = 150; // ms to wait for the dock; there may be none to show

class PanelFullscreen {
    constructor() {
        this.duration = animationTime(250);
        effect.configChanged.connect(() => { this.duration = animationTime(250); });
        effect.animationEnded.connect(this.onEnded.bind(this));
        const update = () => this.update(true);
        effects.stackingOrderChanged.connect(update);
        effects.windowActivated.connect(update);
        effects.desktopChanged.connect(update);
        effects.windowClosed.connect(w => { this.release(w); this.update(true); });
        effects.windowAdded.connect(w => { this.manage(w); this.update(true); });
        for (const w of effects.stackingOrder) {
            this.manage(w);
        }
        this.update(false); // take the current state without animating
    }

    manage(window) {
        window.windowFullScreenChanged.connect(() => this.update(true));
        window.minimizedChanged.connect(() => this.update(true));
        if (window.dock) {
            window.windowHiddenChanged.connect(() => this.dockShown(window));
        }
    }

    isTopPanel(w) {
        return w.dock && w.visible && w.geometry.width > w.geometry.height
            && w.geometry.y <= w.screen.geometry.y;
    }

    isDock(w) {
        return w.dock && w.geometry.width > w.geometry.height
            && w.geometry.y + w.geometry.height >= w.screen.geometry.y + w.screen.geometry.height - 1;
    }

    update(animated) {
        const order = effects.stackingOrder;
        for (let i = 0; i < order.length; i++) {
            const panel = order[i];
            const dock = this.isDock(panel);
            if (!dock && !this.isTopPanel(panel)) {
                continue;
            }
            const cover = order.slice(i + 1).find(w => w.fullScreen && w.visible && !w.minimized
                && !w.deleted && w.onCurrentDesktop && w.screen === panel.screen);
            const covered = cover !== undefined;
            if (covered === panel.slabCovered) {
                continue;
            }
            const first = panel.slabCovered === undefined;
            panel.slabCovered = covered;
            if (!animated || first) {
                continue;
            }
            this.finish(panel);
            if (covered && panel.visible) {
                effects.setElevatedWindow(panel, true); // above the fullscreen window
                this.slideOut(panel, dock);
                this.hold(cover, panel);
            } else if (!covered && !dock) {
                this.slideIn(panel, true);
            }
        }
    }

    move(panel, from, to) {
        return {
            window: panel,
            duration: this.duration,
            curve: QEasingCurve.OutCubic,
            type: Effect.Translation,
            from: { value1: 0, value2: from },
            to: { value1: 0, value2: to }
        };
    }

    slideOut(panel, down) { // set() keeps it out of sight until finish()
        panel.slabOut = set(this.move(panel, 0, down ? panel.geometry.height : -panel.geometry.height));
    }

    slideIn(panel, wait) {
        panel.slabWaiting = 0;
        effects.setElevatedWindow(panel, true);
        const move = this.move(panel, -panel.geometry.height, 0);
        move.duration = animationTime(200);
        if (wait && move.duration > 0) { // not with animations turned off
            move.delay = DOCK_WAIT;
            panel.slabWaiting = Date.now() + DOCK_WAIT;
        }
        panel.slabIn = animate(move);
    }

    dockShown(dock) {
        if (!dock.visible || !this.isDock(dock)) {
            return;
        }
        for (const panel of effects.stackingOrder) {
            if (panel.slabIn !== undefined && panel.slabWaiting > Date.now() && panel.screen === dock.screen) {
                this.finish(panel);
                this.slideIn(panel, false);
            }
        }
    }

    // Keep the panel lifted until its slide and the window have settled. The timer
    // runs on the fullscreen window on purpose: KWin does not survive cancelling an
    // animation of the same window whose end is being reported.
    hold(cover, panel) {
        cover.slabHeld = (cover.slabHeld || []).concat([panel]);
        animate({
            window: cover,
            duration: this.duration + 300 + animationTime(600),
            type: Effect.Generic,
            from: 0.0,
            to: 1.0
        });
    }

    release(cover) {
        const held = cover.slabHeld || [];
        cover.slabHeld = undefined;
        held.forEach(panel => this.finish(panel));
    }

    finish(panel) { // back to its normal place underneath
        if (panel.slabOut !== undefined) {
            cancel(panel.slabOut);
            panel.slabOut = undefined;
        }
        if (panel.slabIn !== undefined) {
            cancel(panel.slabIn);
            panel.slabIn = undefined;
        }
        effects.setElevatedWindow(panel, false);
    }

    onEnded(window) { // KWin always reports animation id 0 here, so go by the window
        if (window.slabHeld) {
            this.release(window);
        } else if (window.slabIn !== undefined) {
            window.slabIn = undefined;
            effects.setElevatedWindow(window, false);
        }
    }
}

new PanelFullscreen();

"use strict";
// KWin draws a fullscreen window over the panel, so the panel vanishes and comes
// back without animation. This slides a top panel out and in at those moments.

class PanelFullscreen {
    constructor() {
        this.duration = animationTime(250);
        effect.configChanged.connect(() => { this.duration = animationTime(250); });
        effect.animationEnded.connect(this.onEnded.bind(this));
        const update = () => this.update(true);
        effects.stackingOrderChanged.connect(update);
        effects.windowActivated.connect(update);
        effects.desktopChanged.connect(update);
        effects.windowClosed.connect(update);
        effects.windowAdded.connect(w => { this.manage(w); this.update(true); });
        for (const w of effects.stackingOrder) {
            this.manage(w);
        }
        this.update(false); // take the current state without animating
    }

    manage(window) {
        window.windowFullScreenChanged.connect(() => this.update(true));
        window.minimizedChanged.connect(() => this.update(true));
    }

    isTopPanel(w) {
        return w.dock && w.visible && w.geometry.width > w.geometry.height
            && w.geometry.y <= w.screen.geometry.y;
    }

    update(animated) {
        const order = effects.stackingOrder;
        for (let i = 0; i < order.length; i++) {
            const panel = order[i];
            if (!this.isTopPanel(panel)) {
                continue;
            }
            const covered = order.slice(i + 1).some(w => w.fullScreen && w.visible && !w.minimized
                && !w.deleted && w.onCurrentDesktop && w.screen === panel.screen);
            if (covered === panel.slabCovered) {
                continue;
            }
            const first = panel.slabCovered === undefined;
            panel.slabCovered = covered;
            if (animated && !first) {
                this.slide(panel, covered);
            }
        }
    }

    slide(panel, out) {
        this.release(panel);
        const up = -panel.geometry.height;
        effects.setElevatedWindow(panel, true); // above the fullscreen window meanwhile
        const move = {
            window: panel,
            duration: this.duration,
            curve: QEasingCurve.OutCubic,
            type: Effect.Translation,
            from: { value1: 0, value2: up },
            to: { value1: 0, value2: 0 }
        };
        if (out) {
            move.from = { value1: 0, value2: 0 };
            move.to = { value1: 0, value2: up };
            // Stay out of sight until the window (or a workspace slide) has settled,
            // then drop back underneath it.
            panel.slabMove = set(move);
            panel.slabTimer = animate({
                window: panel,
                duration: this.duration + animationTime(1200),
                type: Effect.Generic,
                from: 0.0,
                to: 1.0
            });
        } else {
            panel.slabMove = animate(move);
            panel.slabTimer = panel.slabMove;
        }
    }

    release(panel) {
        if (panel.slabMove === undefined) {
            return;
        }
        const ids = [panel.slabMove, panel.slabTimer];
        panel.slabMove = undefined;
        panel.slabTimer = undefined;
        ids.forEach(id => cancel(id));
        effects.setElevatedWindow(panel, false);
    }

    onEnded(window, id) {
        if (window.slabTimer !== undefined && String(window.slabTimer).split(",").includes(String(id))) {
            this.release(window);
        }
    }
}

new PanelFullscreen();

// Slab window decoration. Every edge is computed in whole screen pixels, so the
// frame is the same on all sides at any window size and any display scale.
// Colours and button art come from the Aurorae theme folder of the same name
// (~/.local/share/aurorae/themes/<name>), group [Slabdeco] of <name>rc.
// Applications that do not follow the theme can get their own colour for the strip
// inside the frame: ~/.config/slabframerc, group [Inside], lines "class=#rrggbb".
#include <KConfig>
#include <KConfigGroup>
#include <KDecoration3/DecoratedWindow>
#include <KDecoration3/Decoration>
#include <KDecoration3/DecorationButton>
#include <KDecoration3/DecorationButtonGroup>
#include <KDecoration3/DecorationSettings>
#include <KPluginFactory>
#include <QColor>
#include <QIcon>
#include <QPainter>
#include <QPainterPath>
#include <QStandardPaths>
#include <QSvgRenderer>
#include <cmath>
#include <memory>
#include <KDecoration3/ScaleHelpers>

using namespace KDecoration3;

namespace
{
// logical sizes
constexpr qreal Side = 6.4, TitleHeight = 32, Line = 2.4, Radius = 12;
constexpr qreal Button = 22, ButtonTop = 5, Spacing = 6, Edge = 8, Gap = 8, Grab = 4;

struct Colours {
    QColor title, ink, body, text;
};

class Slab : public Decoration
{
    Q_OBJECT
public:
    explicit Slab(QObject *parent, const QVariantList &args)
        : Decoration(parent, args)
    {
        QString name = args.value(0).toMap().value(QStringLiteral("theme")).toString();
        name.remove(QStringLiteral("__aurorae__svg__"));
        if (name.isEmpty() || name.contains(u'/')) {
            name = QStringLiteral("slab-coral");
        }
        m_dir = QStandardPaths::locate(QStandardPaths::GenericDataLocation,
                                       QStringLiteral("aurorae/themes/") + name,
                                       QStandardPaths::LocateDirectory);
        KConfig rc(m_dir + u'/' + name + QStringLiteral("rc"), KConfig::SimpleConfig);
        const KConfigGroup c = rc.group(QStringLiteral("Slabdeco"));
        const KConfigGroup g = rc.group(QStringLiteral("General"));
        auto read = [](const KConfigGroup &group, const char *key, const char *fallback) {
            return QColor(group.readEntry(key, QString::fromLatin1(fallback)));
        };
        m_active = {read(c, "Title", "#FF7B6B"), read(c, "Ink", "#1C1B19"), read(c, "Body", "#FFF5F0"),
                    read(g, "ActiveTextColor", "#1C1B19")};
        m_inactive = {read(c, "InactiveTitle", "#F5DDD4"), read(c, "InactiveInk", "#4E4942"), m_active.body,
                      read(g, "InactiveTextColor", "#4E4942")};
    }

    bool init() override;
    void paint(QPainter *painter, const QRectF &repaintArea) override;
    QString dir() const
    {
        return m_dir;
    }

private:
    void relayout();
    void readAppColour();
    QColor m_appBody;
    QString m_dir;
    Colours m_active, m_inactive;
    DecorationButtonGroup *m_left = nullptr;
    DecorationButtonGroup *m_right = nullptr;
};

class SlabButton : public DecorationButton
{
    Q_OBJECT
public:
    SlabButton(DecorationButtonType type, Slab *deco, QObject *parent)
        : DecorationButton(type, deco, parent)
        , m_svg(load(deco->dir(), fileFor(type)))
    {
        if (type == DecorationButtonType::Maximize) {
            m_restore = load(deco->dir(), "restore");
        }
    }

    void paint(QPainter *painter, const QRectF &) override
    {
        if (!isVisible()) {
            return;
        }
        const auto window = decoration()->window();
        if (type() == DecorationButtonType::Menu) {
            window->icon().paint(painter, geometry().toRect());
            return;
        }
        QSvgRenderer *svg = (m_restore && isChecked()) ? m_restore.get() : m_svg.get();
        if (!svg || !svg->isValid()) {
            return;
        }
        const bool toggled = isChecked() && type() != DecorationButtonType::Maximize;
        const char *state = !isEnabled() ? "deactivated" : (isPressed() || toggled) ? "pressed" : isHovered() ? "hover" : "";
        QString id = QString::fromLatin1(state);
        if (!window->isActive()) {
            id += id.isEmpty() ? QStringLiteral("inactive") : QStringLiteral("-inactive");
        } else if (id.isEmpty()) {
            id = QStringLiteral("active");
        }
        id += QStringLiteral("-center");
        if (!svg->elementExists(id)) {
            id = QStringLiteral("active-center");
        }
        svg->render(painter, id, geometry());
    }

private:
    static const char *fileFor(DecorationButtonType type)
    {
        switch (type) {
        case DecorationButtonType::Close:
            return "close";
        case DecorationButtonType::Maximize:
            return "maximize";
        case DecorationButtonType::Minimize:
            return "minimize";
        case DecorationButtonType::OnAllDesktops:
            return "alldesktops";
        case DecorationButtonType::KeepAbove:
            return "keepabove";
        case DecorationButtonType::KeepBelow:
            return "keepbelow";
        case DecorationButtonType::Shade:
            return "shade";
        case DecorationButtonType::ContextHelp:
            return "help";
        case DecorationButtonType::ApplicationMenu:
            return "appmenu";
        default:
            return "";
        }
    }
    static std::unique_ptr<QSvgRenderer> load(const QString &dir, const char *name)
    {
        return std::make_unique<QSvgRenderer>(dir + u'/' + QString::fromLatin1(name) + QStringLiteral(".svg"));
    }
    std::unique_ptr<QSvgRenderer> m_svg, m_restore;
};

bool Slab::init()
{
    auto creator = [](DecorationButtonType type, Decoration *deco, QObject *parent) -> DecorationButton * {
        auto button = new SlabButton(type, static_cast<Slab *>(deco), parent);
        const auto w = deco->window();
        // hide what the window cannot do
        auto follow = [button](bool on) {
            button->setVisible(on);
        };
        switch (type) {
        case DecorationButtonType::Close:
            button->setVisible(w->isCloseable());
            QObject::connect(w, &DecoratedWindow::closeableChanged, button, follow);
            break;
        case DecorationButtonType::Maximize:
            button->setVisible(w->isMaximizeable());
            QObject::connect(w, &DecoratedWindow::maximizeableChanged, button, follow);
            break;
        case DecorationButtonType::Minimize:
            button->setVisible(w->isMinimizeable());
            QObject::connect(w, &DecoratedWindow::minimizeableChanged, button, follow);
            break;
        case DecorationButtonType::ContextHelp:
            button->setVisible(w->providesContextHelp());
            break;
        case DecorationButtonType::ApplicationMenu:
            button->setVisible(w->hasApplicationMenu());
            QObject::connect(w, &DecoratedWindow::hasApplicationMenuChanged, button, follow);
            break;
        case DecorationButtonType::Spacer:
            button->setVisible(true);
            break;
        default:
            break;
        }
        return button;
    };
    m_left = new DecorationButtonGroup(DecorationButtonGroup::Position::Left, this, creator);
    m_right = new DecorationButtonGroup(DecorationButtonGroup::Position::Right, this, creator);

    setOpaque(false); // rounded corners
    readAppColour();

    const auto w = window();
    auto again = [this] {
        relayout();
    };
    connect(w, &DecoratedWindow::sizeChanged, this, again);
    connect(w, &DecoratedWindow::maximizedChanged, this, again);
    connect(w, &DecoratedWindow::shadedChanged, this, again);
    connect(w, &DecoratedWindow::nextScaleChanged, this, again);
    connect(w, &DecoratedWindow::scaleChanged, this, again);
    connect(settings().get(), &DecorationSettings::reconfigured, this, [this] {
        readAppColour();
        relayout();
    });
    auto repaint = [this] {
        update();
    };
    connect(w, &DecoratedWindow::activeChanged, this, repaint);
    connect(w, &DecoratedWindow::captionChanged, this, repaint);
    connect(w, &DecoratedWindow::iconChanged, this, repaint);
    for (auto group : {m_left, m_right}) {
        const auto buttons = group->buttons();
        for (auto button : buttons) { // the right group moves when a button comes or goes
            connect(button, &DecorationButton::visibilityChanged, this, again);
        }
    }
    relayout();
    return true;
}

void Slab::readAppColour()
{
    m_appBody = QColor();
    const KConfig config(QStringLiteral("slabframerc"), KConfig::SimpleConfig);
    const KConfigGroup group = config.group(QStringLiteral("Inside"));
    const QStringList names = window()->windowClass().split(u' ', Qt::SkipEmptyParts); // name and class
    for (const QString &name : names) {
        const QColor colour(group.readEntry(name, QString()));
        if (colour.isValid()) {
            m_appBody = colour;
            return;
        }
    }
}

void Slab::relayout()
{
    const auto w = window();
    const qreal scale = w->nextScale();
    auto snap = [scale](qreal v) {
        return snapToPixelGrid(v, scale);
    };
    const bool max = w->isMaximized();
    const qreal side = max ? 0 : snap(Side);
    const qreal top = snap(TitleHeight);
    setBorders(QMarginsF(side, top, side, w->isShaded() ? 0 : side));
    setResizeOnlyBorders(max ? QMarginsF() : QMarginsF(snap(Grab), snap(Grab), snap(Grab), snap(Grab)));

    const qreal width = w->width() + 2 * side;
    setTitleBar(QRectF(0, 0, width, top));
    for (auto group : {m_left, m_right}) {
        const auto buttons = group->buttons();
        for (auto button : buttons) {
            button->setGeometry(QRectF(0, 0, snap(Button), snap(Button)));
        }
        group->setSpacing(snap(Spacing));
    }
    m_left->setPos(QPointF(snap(Edge), snap(ButtonTop)));
    m_right->setPos(QPointF(snap(width - Edge - m_right->geometry().width()), snap(ButtonTop)));
    update();
}

void Slab::paint(QPainter *painter, const QRectF &repaintArea)
{
    const auto w = window();
    const Colours &c = w->isActive() ? m_active : m_inactive;
    const qreal scale = w->scale();
    auto px = [scale](qreal v) {
        return qRound(v * scale);
    };

    painter->save();
    painter->scale(1 / scale, 1 / scale); // from here on: whole screen pixels
    painter->setPen(Qt::NoPen);
    painter->setRenderHint(QPainter::Antialiasing);

    // Not rounded: KWin starts the right and bottom strips at (size - border),
    // so their pixels line up with the true size, even when it is fractional.
    const QRectF outer(0, 0, size().width() * scale, size().height() * scale);
    const int line = px(Line), top = px(borderTop()), radius = w->isMaximized() ? 0 : px(Radius);
    const QRectF inner = w->isMaximized() ? outer : outer.adjusted(line, line, -line, -line);
    QPainterPath outline, inside;
    outline.addRoundedRect(outer, radius, radius);
    inside.addRoundedRect(inner, qMax(0, radius - line), qMax(0, radius - line));

    painter->fillPath(inside, m_appBody.isValid() ? m_appBody : c.body);
    painter->save();
    painter->setClipRect(QRectF(0, 0, outer.width(), top));
    painter->fillPath(inside, c.title);
    painter->restore();
    painter->fillRect(QRectF(inner.left(), top - line, inner.width(), line), c.ink);
    painter->fillPath(outline.subtracted(inside), c.ink);
    painter->restore();

    m_left->paint(painter, repaintArea);
    m_right->paint(painter, repaintArea);

    const qreal from = m_left->geometry().right() + Gap;
    const qreal to = m_right->geometry().left() - Gap;
    if (to > from) {
        const QRectF text(from, 0, to - from, borderTop() - Line);
        painter->save();
        painter->setFont(settings()->font());
        painter->setPen(c.text);
        painter->drawText(text, Qt::AlignLeft | Qt::AlignVCenter,
                          settings()->fontMetrics().elidedText(w->caption(), Qt::ElideRight, int(text.width())));
        painter->restore();
    }
}
}

K_PLUGIN_FACTORY_WITH_JSON(SlabFactory, "slabdeco.json", registerPlugin<Slab>();)

#include "slabdeco.moc"

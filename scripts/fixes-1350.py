#!/usr/bin/env python3
"""Fix the fork-patch hunks that Telegram 13.5.0's reworks made `patch -F3` place wrong.

Telegram 13.5.0 (7494, commit 6121048) rewrote several spots the mehranlatifi83 fork patch
was anchored on. The hunks still applied -- with all their context dropped (fuzz 3, no
offset) -- and landed in the middle of other code, which broke the compile:

- MessagesController.java: the fork's findLastDialogMessage method landed between the
  arguments of a setDialogsLoadOffset call, and its pageEnd block inside the fullUsers loop.
  Upstream 13.5.0 itself now starts the next dialogs page after the page's last dialog (the
  offsetMessage loop in loadDialogs), so both hunks are simply obsolete: the misplaced
  insertions are removed.
- InstantCameraView2.java: the two flash-button content descriptions landed among the
  texture-view setup (before the flash button is even created) and as dead code after a
  return inside the touch handler. Their anchors still exist: each line is put back next to
  its anchor.
- DialogsActivity.java: the swipe-action accessibility block (a field and three methods) got
  squeezed between `if (isDialogPinned(dialog)) {` and its pinnedCount++ body -- class
  members inside a method body, a compile error. The block is cut out of there and put back
  at class level, right before isDialogPinned().
- ResaleGiftsFragment.java: the filter-pill a11y block landed inside updateCollapse(), where
  the filter and pill it names are not even in scope. The pills themselves are gone from
  13.5.0's rewritten UI (sort/model/backdrop/pattern buttons instead), so the block is removed.
- ChatActionCell.java: the fork's gift-offer/wallet/star-gift accessibility block (offered
  actions plus the three tap handlers) names onchainOffer, OnchainGiftOffers, walletActionLayout
  and starGiftLayout, none of which exist any more in 13.5.0's rewritten ChatActionCell, so the
  block cannot compile there; it is removed whole. On a Telegram that still has the feature
  (the fork's own 13.2.x tree) nothing is removed.
- everywhere: the classic drawer's bot entries and the story media-area descriptions still
  spell a few TL classes the pre-tlgen way (TLRPC.TL_attachMenuBot, TLRPC.TL_attachMenuBotIcon,
  TLRPC.TL_availableReaction, TLRPC.TL_messages_toggleBotInAttachMenu and the TL_stories media
  areas), names 13.5.0 moved into the generated org.telegram.tlgen package that apply-a11y.py's
  rename table does not know yet -- javac rejects them with `cannot find symbol`. They are
  rewritten here, tree-wide, with word boundaries; on a Telegram whose TLRPC.java has no TLGen_
  names (13.4.x and older) the old spellings are the correct ones and nothing is touched.

Run this after scripts/apply-a11y.py, on the tree it leaves behind (cwd = the parent of
telegram/, the same place apply-a11y.py runs from). It is idempotent: on a Telegram where
the hunks landed where the fork had them, or under a newer apply-a11y.py that places them
itself, nothing is found to fix and nothing happens.
"""
from pathlib import Path


def _prev_nonblank_before(text: str, pos: int) -> str:
    head = text[:pos].rstrip("\n")
    return head.rsplit("\n", 1)[-1] if head else ""


def _fix_messages_controller() -> None:
    f = Path("telegram/TMessagesProj/src/main/java/org/telegram/messenger/MessagesController.java")
    if not f.exists():
        return
    t = f.read_text(encoding="utf-8")
    removed = []

    # the misplaced findLastDialogMessage method (a class member between call arguments)
    start = "    /** The top message of the last dialog of a page that has it among the page's messages, null for none. */\n"
    end = "        return null;\n    }\n\n"
    i = t.find(start)
    if i != -1 and t.count(start) == 1:
        prev = _prev_nonblank_before(t, i)
        if not (prev.rstrip().endswith(";") or prev.rstrip().endswith("}")):
            j = t.find(end, i)
            if j != -1:
                t = t[:i] + t[j + len(end):]
                removed.append("the obsolete findLastDialogMessage method (upstream 13.5.0 starts the next page after the page's last dialog itself)")

    # the misplaced pageEnd block (statements inside the fullUsers loop)
    start2 = ("                // The next page starts after the last dialog of this one, in the order the server sent\n")
    end2 = ("                final TLRPC.Message pageEnd = findLastDialogMessage(dialogsRes);\n"
            "                if (pageEnd != null) {\n"
            "                    lastMessage = pageEnd;\n"
            "                }\n")
    i = t.find(start2)
    if i != -1 and t.count(start2) == 1:
        prev = _prev_nonblank_before(t, i)
        if prev.strip() != "long dialogsLoadOffsetAccess = 0;":
            j = t.find(end2, i)
            if j != -1:
                t = t[:i] + t[j + len(end2):]
                removed.append("the obsolete pageEnd block")

    if removed:
        f.write_text(t, encoding="utf-8")
        for r in removed:
            print("fixes-1350: MessagesController.java: removed %s" % r)


def _fix_instant_camera() -> None:
    f = Path("telegram/TMessagesProj/src/main/java/org/telegram/ui/Components/InstantCameraView2.java")
    if not f.exists():
        return
    t = f.read_text(encoding="utf-8")
    ctor = "        flashButton.setContentDescription(LocaleController.getString(R.string.AccDescrCameraFlashOff));\n"
    upd = "        flashButton.setContentDescription(LocaleController.getString(enabled ? R.string.AccDescrCameraFlashOn : R.string.AccDescrCameraFlashOff));\n"
    ctor_anchor = "        flashButton.setOnClickListener(view -> toggleFlash());\n"
    upd_anchor = "        boolean enabled = stateInfo != null && stateInfo.isFlashEnabled();\n"
    moved = []
    for line, anchor, what in ((ctor, ctor_anchor, "the constructor description"),
                                (upd, upd_anchor, "the state description")):
        if anchor + line in t:
            continue  # already in place
        lines = t.split("\n")
        where = [k for k, l in enumerate(lines) if l.strip() == line.strip()]
        if not where:
            continue  # not this Telegram: nothing to move
        del lines[where[-1]]
        t = "\n".join(lines)
        if t.count(anchor) != 1:
            print("fixes-1350: InstantCameraView2 %s is dropped this build: its anchor moved again" % what)
            continue
        t = t.replace(anchor, anchor + line, 1)
        moved.append(what)
    if moved:
        f.write_text(t, encoding="utf-8")
        print("fixes-1350: InstantCameraView2.java: flash descriptions moved back next to their anchors (%s)" % "; ".join(moved))


def _fix_dialogs_swipe() -> None:
    f = Path("telegram/TMessagesProj/src/main/java/org/telegram/ui/DialogsActivity.java")
    if not f.exists():
        return
    t = f.read_text(encoding="utf-8")
    start = ("    // what a swipe on a chat does, worked out as the swipe works it out, for a screen reader that\n"
             "    // cannot swipe a row. -1 where a swipe does nothing\n")
    end = ("        AndroidUtilities.makeAccessibilityAnnouncement(getString(delta < 0 ? R.string.AccActionReorderUp : R.string.AccActionReorderDown));\n"
           "    }\n\n")
    anchor = "    private boolean isDialogPinned(TLGen_Dialog dialog) {\n"
    i = t.find(start)
    if i == -1:
        return  # not this Telegram: nothing to do
    prev = _prev_nonblank_before(t, i)
    if not prev.rstrip().endswith("{"):
        return  # already at class level: leave it
    j = t.find(end, i)
    if j == -1 or t.count(start) != 1:
        print("fixes-1350: DialogsActivity swipe a11y block is left as it landed: its end marker is not found")
        return
    block = t[i:j + len(end)]
    t = t.replace(block, "", 1)
    if t.count(anchor) == 1:
        t = t.replace(anchor, block + anchor, 1)
        print("fixes-1350: DialogsActivity.java: swipe-action accessibility block moved back to class level, before isDialogPinned()")
    else:
        print("fixes-1350: DialogsActivity.java: swipe a11y block is cut out this build: no isDialogPinned() left to put it next to")
    f.write_text(t, encoding="utf-8")


def _fix_resale_gifts() -> None:
    f = Path("telegram/TMessagesProj/src/main/java/org/telegram/ui/Gifts/ResaleGiftsFragment.java")
    if not f.exists():
        return
    t = f.read_text(encoding="utf-8")
    start = "        filter.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);\n"
    i = t.find(start)
    if i == -1 or t.count(start) != 1:
        return  # not this Telegram: nothing to do
    prev = _prev_nonblank_before(t, i)
    if "filter.performClick()" in prev:
        return  # right after the pill's click wiring: the home the fork wrote it for
    end = "        });\n"
    j = t.find(end, i)
    if j == -1:
        print("fixes-1350: ResaleGiftsFragment filter-pill a11y block is left as it landed: its end marker is not found")
        return
    t = t[:i] + t[j + len(end):]
    f.write_text(t, encoding="utf-8")
    print("fixes-1350: ResaleGiftsFragment.java: removed the filter-pill a11y block (13.5.0's rewritten UI has no filter pills, and it landed out of scope anyway)")


_TLGEN_MISSING = (
    ("TLRPC.TL_attachMenuBot", "TLGen_AttachMenuBot_attachMenuBot"),
    ("TLRPC.TL_attachMenuBotIcon", "TLGen_AttachMenuBotIcon"),
    ("TLRPC.TL_availableReaction", "TLGen_AvailableReaction"),
    ("TLRPC.TL_messages_toggleBotInAttachMenu", "TLMethod_messages_toggleBotInAttachMenu"),
    ("TL_stories.MediaArea", "TLGen_MediaArea"),
    ("TL_stories.TL_mediaAreaChannelPost", "TLGen_MediaArea_mediaAreaChannelPost"),
    ("TL_stories.TL_mediaAreaUrl", "TLGen_MediaArea_mediaAreaUrl"),
    ("TL_stories.TL_mediaAreaVenue", "TLGen_MediaArea_mediaAreaVenue"),
    ("TL_stories.TL_mediaAreaGeoPoint", "TLGen_MediaArea_mediaAreaGeoPoint"),
    ("TL_stories.TL_mediaAreaStarGift", "TLGen_MediaArea_mediaAreaStarGift"),
    ("TL_stories.TL_mediaAreaWeather", "TLGen_MediaArea_mediaAreaWeather"),
)


def _tlgen_missing_renames() -> None:
    """Rewrite the moved TL schema names apply-a11y.py's rename table does not know
    yet, on the finished tree, in every Java file. Word boundaries keep the pairs
    apart (TL_attachMenuBot never touches TL_attachMenuBots). Files that come to
    use TLGen_ types get the org.telegram.tlgen wildcard import, the way
    apply-a11y.py does it. Guarded: on a Telegram whose TLRPC.java has no TLGen_
    names at all (13.4.x and older) nothing is rewritten."""
    import re
    tlrpc = Path("telegram/TMessagesProj/src/main/java/org/telegram/tgnet/TLRPC.java")
    if not tlrpc.exists():
        return
    if "TLGen_" not in tlrpc.read_text(encoding="utf-8", errors="replace"):
        return
    rxs = [(re.compile(re.escape(a) + r"\b"), b) for a, b in _TLGEN_MISSING]
    root = Path("telegram/TMessagesProj/src/main/java")
    files = renames = imports = 0
    for p in root.rglob("*.java"):
        try:
            t = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        new = t
        n = 0
        for rx, repl in rxs:
            new, k = rx.subn(repl, new)
            n += k
        if n == 0:
            continue
        if "TLGen_" in new and "org.telegram.tlgen" not in new and "package org.telegram.tlgen" not in new:
            m = list(re.finditer(r"(?m)^import [^\n]*;\n", new))
            if m:
                pos = m[-1].end()
                new = new[:pos] + "import org.telegram.tlgen.*;\n" + new[pos:]
                imports += 1
        p.write_text(new, encoding="utf-8")
        files += 1
        renames += n
    if renames:
        print("fixes-1350: rewrote %d pre-tlgen name(s) in %d file(s), added %d tlgen import(s)"
              % (renames, files, imports))


def _fix_story_media_areas() -> None:
    f = Path("telegram/TMessagesProj/src/main/java/org/telegram/ui/Stories/StoryMediaAreasView.java")
    if not f.exists():
        return
    t = f.read_text(encoding="utf-8")
    # 13.5.0 carries the fork's lastMediaAreas field upstream now (as TLGen_MediaArea);
    # the fork patch adds it a second time and javac rejects the duplicate. The fork's
    # copy is the one that follows its getAreaContentDescription method; upstream's own
    # field stays.
    field = "    private ArrayList<TLGen_MediaArea> lastMediaAreas;\n"
    if t.count(field) != 2:
        return  # the fork's own tree (only the patch's copy) or nothing landed: leave it
    method = "    private static String getAreaContentDescription("
    i = t.find(method)
    if i == -1:
        return
    j = t.find(field, i)
    if j == -1:
        return
    t = t[:j] + t[j + len(field):]
    f.write_text(t, encoding="utf-8")
    print("fixes-1350: StoryMediaAreasView.java: removed the fork's duplicate lastMediaAreas field (13.5.0 has its own now)")


def _fix_chat_action_cell() -> None:
    f = Path("telegram/TMessagesProj/src/main/java/org/telegram/ui/Cells/ChatActionCell.java")
    if not f.exists():
        return
    t = f.read_text(encoding="utf-8")
    # the feature this block describes still exists on the fork's own 13.2.x base: leave it alone
    if "boolean hasWalletActionLayout(" in t:
        return
    removed = []

    # the offered actions (onchain gift offer, wallet transfer, star gift) inside
    # onInitializeAccessibilityNodeInfo
    start = "        if (onchainOffer != null) {\n"
    end = ("            info.addAction(new AccessibilityNodeInfo.AccessibilityAction("
           "AccessibilityNodeInfo.ACTION_CLICK, starGiftLayout.getAccessibilityButtonLabel()));\n"
           "        }\n")
    i = t.find(start)
    if i != -1 and t.count(start) == 1:
        j = t.find(end, i)
        if j != -1 and t.count(end) == 1:
            span = t[i:j + len(end)]
            if span.count("{") == span.count("}"):
                t = t[:i] + t[j + len(end):]
                removed.append("the obsolete gift-offer/wallet/star-gift actions block")
            else:
                print("fixes-1350: ChatActionCell offered block is left as it landed: unbalanced braces")
        else:
            print("fixes-1350: ChatActionCell offered block is left as it landed: its end marker is not found")

    # the matching tap handlers at the top of the fork's performAccessibilityAction
    start2 = "        if (action == AccessibilityNodeInfo.ACTION_CLICK && onchainOffer != null) {\n"
    end2 = ("            starGiftLayout.performAccessibilityClick();\n"
            "            return true;\n"
            "        }\n")
    i = t.find(start2)
    if i != -1 and t.count(start2) == 1:
        j = t.find(end2, i)
        if j != -1:
            span = t[i:j + len(end2)]
            if span.count("{") == span.count("}"):
                t = t[:i] + t[j + len(end2):]
                removed.append("the matching tap handlers in performAccessibilityAction")
            else:
                print("fixes-1350: ChatActionCell tap handlers are left as they landed: unbalanced braces")
        else:
            print("fixes-1350: ChatActionCell tap handlers are left as they landed: their end marker is not found")

    if removed:
        f.write_text(t, encoding="utf-8")
        for r in removed:
            print("fixes-1350: ChatActionCell.java: removed %s (13.5.0's rewritten ChatActionCell has none of what they name)" % r)


def main() -> int:
    if not Path("telegram/TMessagesProj").exists():
        print("ERROR: telegram/TMessagesProj not found (run this from the parent of telegram/, after scripts/apply-a11y.py)")
        return 1
    _tlgen_missing_renames()
    _fix_story_media_areas()
    _fix_messages_controller()
    _fix_instant_camera()
    _fix_dialogs_swipe()
    _fix_resale_gifts()
    _fix_chat_action_cell()
    print("fixes-1350 done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

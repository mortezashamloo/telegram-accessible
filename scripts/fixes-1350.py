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


def main() -> int:
    if not Path("telegram/TMessagesProj").exists():
        print("ERROR: telegram/TMessagesProj not found (run this from the parent of telegram/, after scripts/apply-a11y.py)")
        return 1
    _fix_messages_controller()
    _fix_instant_camera()
    _fix_dialogs_swipe()
    _fix_resale_gifts()
    print("fixes-1350 done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

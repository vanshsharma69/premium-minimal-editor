# How to use your video editor

## Start an edit (new Claude Code conversation)

1. Put your raw clip in `01_Raw_Footage`. It is only read, never changed.
2. Write in normal words, English or Hinglish, for example:
   - "Is video ko professionally edit karo: 01_Raw_Footage/myclip.mp4"
   - "Edit this video in Premium Minimal style"
   - or type `/premium-minimal-editor`
3. Claude looks at the clip and shows **five editing directions**. Nothing is edited yet.
4. Answer with a number ("2") or a mix ("captions from 2, sound from 5").
5. **Scene plan.** Claude sends a page with every sentence of your video and 2 to 4 scene ideas for each. Click what you like, write notes, press "Copy my plan" and paste it in the chat. Or just say "ok". No time? Say "seedha bana do" and this step is skipped.
6. Claude edits, checks the finished file twice and puts it in `04_Exports/Drafts`.
7. Say what to change ("bigger captions", "less music"). Only the changed part of the plan is edited, then it is rendered again.
8. Say "approved" and the video moves to `Reels_9x16` or `YouTube_16x9`.

## The style

- **Premium Minimal**: calm and expensive. White paper, black chalk and blue worlds, one thick line that leads to the words, ink figures, few big italic words. Good for business and personal brands. Pictures of the scenes are in `components/lookbook`.

## Teach it your taste

- For one video: "In this video, no whoosh sounds."
- For always: "**Always** use yellow key words" or "hamesha". Only words like these change your lasting preferences.
- Saved in `feedback/preferences.json` (lasting) and `feedback/project_notes.json` (one video).

## Add new reference videos

1. Copy them into `02_Assets/References/Shoot editing References`.
2. Say "Learn these new reference videos".
3. Only new or changed files are analysed. What was learned before stays.

## Good raw clips give better edits

- Film in the highest quality, with light on the face.
- Keep some free space above and beside the head: big words can go there.
- Record near the phone or with a mic. Echo cannot be fully removed.
- Pauses and mistakes are fine. They get cut.

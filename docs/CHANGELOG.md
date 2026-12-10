# Changelog

Everything that has been built, changed and fixed in the Project Management Platform, from the first commit on 2026-10-01 until now.

How to read this file:

1. **[Change requests from the team](#change-requests-from-the-team)** comes first. Each time the team asked for something to be done differently, it shows what it was **before**, what the team **asked**, and what was **changed**, with the issue, the PR and the files involved.
2. **[History by date](#history-by-date)** lists every spec, ticket and fix, newest first, split into **New**, **Changed** and **Fixed**.
3. **[All commits](#all-commits)** is the complete commit list, oldest first, so nothing is missing.

Numbers like #24 are GitHub issues or pull requests on [vives-project-xp/ProjectManagementPlatform](https://github.com/vives-project-xp/ProjectManagementPlatform). A **spec** is a parent issue that describes a feature; its **tickets** are the sub-issues, each implemented in one PR. Every PR runs CI (Ruff, backend and frontend tests), and after merging into `main` the Deploy workflow puts it live on the VIVES VM.

---

## Change requests from the team

Newest first. Each request has the same four parts: **Before**, **Asked**, **Changed**, **Where**.

### R37. Demo card buttons in one column (2026-12-11)

**Before.** On the Demo card each button followed its text, so one sat under its Project and the next one at the right of it, depending on the length of the text.

**Asked.** *"buttons niet geordend, fix dit, ene is rechterkant, niet goed"*.

**Changed.** Every line of the Demo card has its text on the left and its button on the right, all buttons as wide and on one line; on a phone the button goes under its text, full width.

**Where.** Frontend `demo_tools.py`.

### R36. Extra emoji are dropped instead of refused (2026-12-10)

**Before.** The school's AI often put 3 or more emoji in a post. The check refused the whole answer every time (*"Try 1 of 3 didn't work (The AI's answer broke the rules: at most 2 emoji.)"*), so some Post suggestions never got made.

**Asked.** *"it keeps looping Try 1 of 3 didn't work (The AI's answer broke the rules: at most 2 emoji.)"* (while preparing the demo of 17 December).

**Changed.** Only the first 2 emoji of the AI's title and caption are kept; the rest are dropped, with the invisible characters that belong to them. This applies to Post suggestions and the Weekly slideshow. A reviewer's own text still may have at most 2.

**Where.** Backend `services/post_ai.py` (`fewer_emoji`), `services/slideshows.py`; `tests/test_post_suggestions.py`.

### R35. Security audit fixes (2026-12-10)

**Before.** A multi-agent audit checked every route and service for data of other Projects, and today's changes for bugs. Six findings held up after an independent check (none high):
1. A Guest who later became a Member or Client of the same Project kept a hidden Guest row, so after being moved or unlinked they could still read and write in that Chat.
2. Edit on a Scheduled post at the moment it was published could say "saved" while Instagram got the old text.
3. The same for TikTok videos and the Weekly slideshow.
4. The missing-spaces fix (R33) split names such as *www.VIVES.be* and *Node.JS*.
5. The login page's "back to" link accepted a backslash (`/\evil.example`), which browsers read as another site.
6. The notifications endpoint showed every User the newest Chat message number of the whole platform.

**Asked.** *"ja doe ze alle 6"*.

**Changed.**
1. Becoming a Member or Client of a Project ends a Guest place there; migration `0040` removes the rows that already existed.
2. and 3. The publishing jobs read the post's text again after locking it, and an Edit waits for a TikTok video or slideshow that is being sent, then says it isn't Scheduled any more.
4. After . ! ? a space is only put back before a capitalised word (*Swipe*), not before capitals (*VIVES*, *JS*).
5. Only plain paths of this site are accepted after login (no backslash, tab or newline).
6. The number counts only your own Chats.

**Where.** Backend `services/memberships.py`, `clients.py`, `publishing.py`, `tiktok_posts.py`, `suggestions.py`, `slideshows.py`, `post_ai.py`, `chat.py`, `api/chat.py`, migration `0040`; frontend `pages.py`; tests in `test_chat_guests`, `test_client_chat`, `test_notifications`, `test_post_suggestions`, frontend `test_login`.

### R34. Removed people can't see a Project's files any more (2026-12-10)

**Before.** A Client removed from a Project could still open a Chat photo he had seen before. The backend did refuse him (checked in the logs), but the site let the browser keep Chat files, Project photos and Weekly update media for 24 hours, so his browser showed its own copy.

**Asked.** *"i can legit go to any file that gets uploaded by any group without getting rights to the group … add safety, check all other features too if its protected"*.

**Changed.**
- Chat files, Project photos and Weekly update photos and videos are sent with `Cache-Control: no-store`: every view goes through the backend's access check, so someone removed from a Project loses access at once.
- Checked every API route: all need a logged-in User except logging in and TikTok's short-lived photo links; every route a Student or Client can reach checks that it is their own Project (Chat, files, photos, media, planning, Weekly updates, followed Projects). Teachers and the Superuser see every Project by design (they moderate every Chat, spec #91).
- A new test fails when an API route without a login check is ever added.

**Where.** Frontend `chat_page.py`, `photos.py`, `social_page.py`; backend `tests/test_every_route_is_protected.py`; frontend `tests/test_chat_files.py`.

### R33. Missing spaces in the AI's text (2026-12-10)

**Before.** The AI sometimes left out spaces: *"…echte softwareteams.Swipe voor een kijkje…"*, *"Wat eenShot deze week!"*.

**Asked.** *"de spaties zijn er soms niet bij de description suggestions, kan je dit fixen ook"*.

**Changed.**
- A missing space after a full stop, question mark or exclamation mark before a capital, or after a comma between two words, is put back in every new Post suggestion and Weekly slideshow text. Addresses (*vives.be*), numbers (*1,5*) and times (*16:00*) stay as they are.
- The AI's instructions now ask for normal spacing. A space missing between two words (*eenShot*) can't be repaired safely (names like TikTok or GitHub look the same), so the reviewer still fixes those in Review.

**Where.** Backend `services/post_ai.py` (`tidy`, instructions), `services/slideshows.py`; `tests/test_post_suggestions.py`.

### R32. Edit a Scheduled post (2026-12-10)

**Before.** To change a Scheduled post's text it had to be pulled back to Review and Posted again, which gave it a new Posting time.

**Asked.** *"shouldnt we add an edit button so teachers and superusers can still edit the scheduled posts"*.

**Changed.**
- An **Edit** button on every Scheduled row (Instagram post, TikTok video, Weekly slideshow) opens the title and caption; **Save** keeps the Posting time and photo. The same rules as in Review (length, fixed hashtags, emoji). A post that went out meanwhile can't be changed.
- A TikTok video sent to the inbox now says on its card (and under the inbox switch) that TikTok takes no text with a video: copy the caption and paste it in the app. (The slideshow does get its text: TikTok's photo route takes it.)

**Where.** Backend `suggestions.edit_scheduled_text`, `slideshows.edit_scheduled_text`, `PUT /api/post-suggestions/{id}/scheduled-text`, `PUT /api/slideshows/{id}/scheduled-text`; frontend `scheduled_page.py` (`_editing`), `review_page.py`, `api.py`; `docs/user-guide.md`.

### R31. Open a photo or video big on Scheduled posts (2026-12-10)

**Before.** The thumbnails on Scheduled posts were small and a video was only a dark tile with a play sign.

**Asked.** *"can u make it so we can click the video in this box and it opens bigger?"*.

**Changed.** Clicking a thumbnail (Scheduled, To post today, Published lately) opens the photo big, or plays the video, in a window with **Close**.

Also: *Publish now (demo)* / *Send now (demo)* stay greyed out after a reload while the post is on its way (its time has come and no failed try waits), so they can't be pressed again.

**Where.** Frontend `scheduled_page.py` (`_thumbnail`, `_open_big`); `tests/test_tiktok_posts.py`.

### R30. Times entered as 24-hour hh:mm (2026-12-10)

**Before.** The time fields were the browser's own, which follows the browser's language: 2:30 PM in English.

**Asked.** *"ja doe de tijden ook 24 uur"*.

**Changed.** Every time field (deadline, meeting, weekly meeting, Top 3 deadline) reads **hh:mm, 24-hour**, with a clock icon to pick the time.

**Where.** Frontend `shell.py` (`time_input`), `times.py` (`clock_time`), `planning.py`, `top3_page.py`; `tests/test_times.py`.

### R29. Dates entered as dd/mm/yyyy (2026-12-10)

**Before.** The date fields (deadlines, meetings, skipping a weekly meeting, the Top 3 deadline) were the browser's own, which follows the browser's language: mm/dd/yyyy in English.

**Asked.** *"change mm/dd/yyyy to dd/mm/yyyy"*.

**Changed.** Every date field reads **dd/mm/yyyy**, whatever the browser's language, with a calendar icon to pick the date (weeks start on Monday). Typed dates are read day first.

**Where.** Frontend `shell.py` (`date_input`), `times.py` (`iso_date`, `moment_from`), `planning.py`, `top3_page.py`; `tests/test_times.py`.

### R28. Clients get their own Planning tab (2026-12-10)

**Before.** A Client saw a followed Project's planning as a card on that Project's page, in the old plain list.

**Asked.** *"add planning same way as we did in students to clients, they still got old view"*.

**Changed.**
- Clients have a **Planning** item in the menu (after My projects): the deadlines and meetings of every Active Project they follow in the same day cards as the Students' Planning (R22), read-only, with each Project's weekly meeting on top. A deadline for every Project shows once.
- A followed Project's page no longer shows the planning card.

**Where.** `planning.py` (`_client_planning`; `/planning` now also for Clients; `my_planning_card` removed), `shell.py` (Client navigation), `my_projects_page.py`; `tests/test_client_projects.py`.

### R27. Scheduled posts: bigger buttons, Send now once, why sending failed (2026-12-10)

**Before.** *Pull back*, *Publish now (demo)* and *Send now (demo)* were small. *Send now* could be pressed again and again, and when TikTok refused the slideshow (*app_version_check_failed*: the TikTok app on the account's phone was too old for the inbox) the row only said *Scheduled*.

**Asked.** *"deze knoppen zijn wel te klein hoor, de pull back & send now dingen, maak dit groter"*, *"its not normal that i can send now 4 times+"*, *"add auto update for tiktok then though so it doesnt happen anymore"*.

**Changed.**
- The row buttons are normal size.
- *Publish now* / *Send now* grey out after a press; the backend refuses a second press while it is on its way (*"It is already on its way: give it a minute."*), but allows it again after a failed try.
- A Scheduled row shows why its last try failed, in red, and that it is tried once more.
- TikTok's *app_version_check_failed* now reads: update the TikTok app on the account's phone (and switch on automatic updates in the App Store / Play Store), then send it again. The platform can't update the phone's app itself.

**Where.** Backend `services/demo.py` (`ON_ITS_WAY`, `_on_its_way`), `services/tiktok.py` (`KNOWN_ERRORS`); frontend `scheduled_page.py`, `demo_tools.py`.

### R26. "Goes to" line above Post (2026-12-10)

**Before.** The Post button didn't say where the post would go.

**Asked.** *"why does it not show if its going on instagram or tiktok?"*, then *"ye add that line its useful"*.

**Changed.** Above Post on a suggestion a line **Goes to: Instagram**, which follows the Also on TikTok tick and the inbox switch (*+ TikTok (posted directly)* or *+ the TikTok inbox (add sound in the app)*). The Weekly slideshow says **Goes to: the TikTok inbox (choose the song in the app)**.

**Where.** Frontend `review_page.py` (`goes_to`), `slideshow_card.py`.

### R25. TikTok videos to the inbox, to add sound or music (2026-12-10)

**Before.** A video ticked **Also on TikTok** was posted straight on TikTok (Direct Post) with its own sound; only the Weekly slideshow went to the TikTok inbox for a song.

**Asked.** *"also do the inbox for videos, so also non slideshows so we can add sound or music if we want to"*.

**Changed.**
- Under **Also on TikTok** a switch **Send it to the TikTok inbox: add sound or music in the app and post it there**. Then who can see it and the interaction switches aren't asked (they're chosen in the app), so the Fill in first popup doesn't ask for them.
- At its Posting time the video is uploaded to the account's TikTok inbox and waits on **To post today** (*In the TikTok inbox*: add sound, paste the caption, choose who can see it, post, press **Posted**). Scheduled posts shows it as *Scheduled · to the inbox*.

**Where.** Alembic `0039` (`tiktok_posts.to_inbox`, state `in_inbox`), `services/tiktok.py` (`send_video_to_inbox`), `services/tiktok_posts.py`, `api/social.py`, `testing.FakeTikTok`; frontend `review_page.py`, `scheduled_page.py`, `social_page.py`; `docs/tiktok.md`.

### R24. Scheduled posts in day cards, like Planning (2026-12-10)

**Before.** Scheduled posts was a long list of big cards and loose lines per channel (Instagram, then TikTok, then the Weekly slideshow), each with its own To post today / Scheduled / Published headings.

**Asked.** *"make 4 mockups for /scheduled-posts, layout is ugly, make the same as planning tab"*; the team chose mock-up **D**.

**Changed.**
- Four counts on top: to post by hand (red edge when not 0), going out today, Scheduled, published lately.
- **To post today**: the cards to publish by hand, of every channel, with a red edge and a channel tag.
- **Scheduled**: every channel together in Planning's day cards (red calendar sheet for today): time, photo, Instagram / TikTok / Slideshow tag, title (the caption as a tooltip), Project chip, state, Pull back (and Publish now while the demo tools are on).
- **Published lately**: a photo grid with the channel tag, date and a View link.

**Where.** `scheduled_page.py`, `planning.py` (`date_block` shared), `demo_tools.py` (smaller button).

### R23. A popup when a required field of a post is empty (2026-12-10)

**Before.** Pressing Post with Also on TikTok ticked but "Who can see it" empty only showed a small error line at the top of the suggestion's card, easily missed (it was missed in the Product Owner demo).

**Asked.** *"make a warning popup when posting tiktok video but the for who isnt selected ... do this for all the requires fields, with a popup"*.

**Changed.**
- Post (Post suggestions) checks every required field first and shows a **Fill in first** popup listing what is missing: the photo or video, a title, a caption, and who can see the video on TikTok (that field also turns red and is labelled "required").
- Save without a photo or video, and Post of the Weekly slideshow without a title or caption, use the same popup.

**Where.** `shell.py` (`missing_fields`), `review_page.py` (`_missing`), `slideshow_card.py`; `tests/test_tiktok_posts.py`.

### R22. Students get their own Planning tab (2026-12-10)

**Before.** A Student saw their Project's planning as a card on My project, in the old plain list.

**Asked.** *"can u do the same layout for planning for student as the teacher? and also add a seperate planning tab to the student, remove the planning tab inside my project for student"*.

**Changed.**
- Students have a **Planning** item in the menu (after Weekly update): their own Project's deadlines and meetings in the same day cards as staff's Planning screen (R21), read-only, with the weekly meeting on top.
- My project no longer shows the planning card. Clients still see a followed Project's planning on My projects.

**Where.** `planning.py` (`_student_planning`; `/planning` now also for Students), `shell.py` (Student navigation), `my_project_page.py`; `tests/test_planning.py`.

### R21. Planning screen: a card per day (2026-12-10)

**Before.** The Planning screen was a plain list: a grey Today banner, then per day a heading and lines like "03/12/2026 14:00–14:30 · Meeting" with the Project, place and note under it in small grey text.

**Asked.** *"kan je de planning op de site mooier maken? maak 4 voorbeelden"*; of the four mock-ups (timeline, day cards, week view, overview with filters) the team chose **B, day cards**.

**Changed.**
- Every day is a card with a calendar sheet on the left (weekday, day, month); today's sheet is red and comes first, so the separate Today banner left this screen (it stays on the Project page and My project).
- Each item shows its time, a **Meeting** (black) or **Deadline** (red) tag, the title, the place with a pin, and the Project (or "All Projects") as a light-blue chip; edit and delete stay on the right for deadlines for all Projects.
- Earlier days are folded under "Earlier (n)", greyed, newest first.
- "Only my Projects" is a switch; "New deadline for all Projects" is the red main button. No weekly meetings shows a line instead of an empty table.

**Where.** `frontend/src/pmp_frontend/planning.py` (`_day_cards`, `_day_card`, `_card_row`, `_date_block`, `_tag`); `tests/test_planning.py`.

### R20. No Programme and Year any more (2026-12-10)

**Before.** Every Student had a Programme (from a list the Superuser managed) and a Year (1, 2, 3 or International). VIVES login read both from Authentik attributes and refused a Student without them ("Your programme or year is missing"), so Students whose Authentik account had no such attributes couldn't log in.

**Asked.** *"we would like to remove year & programme information, its not needed, so that way login also works"*.

**Changed.**
- Programme and Year are gone everywhere: the Programmes screen and menu item, the fields in New user, User details and Import CSV, the Programme/Year filters and columns on Members, Users and Top 3, and "Made by" lists only names.
- VIVES login needs only the Role group. Programme/Year attributes that Authentik still sends are ignored, and the two attribute-name fields left the VIVES login screen.
- Migration `0038` drops `users.programme`, `users.year`, the `programmes` table and the two attribute names. The values are still in the backups taken before the change.

**Where.** #179; `models.py`, `services/users.py`, `services/vives_login.py`, `api/users.py`, `api/students.py`, `api/top3.py`, `api/projects.py`, `api/vives_login.py`; `programmes.py` (api, service, page) deleted; `users_page.py`, `user_import.py`, `members_page.py`, `top3_page.py`, `projects_page.py`, `vives_login_page.py`, `shell.py`; `docs/authentik.md`, `CONTEXT.md`.

### R19. The Project page in two columns, the Chat as an icon (2026-12-03)

**Before.** The Project page was one long column of cards on the left half of the screen, with an outlined **CHAT** button far away at the top right. A Client's Project page had no way to the Chat except the menu.

**Asked.** *"can u also make this centered? The whole table ... maybe make it double size and add 50/50 on the right side so its less long and just double width with 2 sections, also the chat button on the right is ugly, suggest me something else, and i noticed that client does not have this button"*. Of three proposals the team chose **an icon next to the title**.

**Changed.**
- The Project page is centered, twice as wide, in two columns: Status, details, Members, Clients and Made by on the left; Photo, repository, Trello, Planning and Weekly updates on the right. On narrow screens they stand one under the other.
- The Chat is a round chat icon right next to the Project's title, with a red count of Unread messages. A Client's Project page has the same icon.

**Where.** `projects_page.py` (`PAGE_WIDTH`, `COLUMN`, markers `project-columns`, `project-left`, `project-right`), `shell.chat_icon` (markers `open-chat`, `open-chat-unread`), `my_projects_page.py`.

### R18. The VIVES favicon (2026-11-26)

**Before.** The browser tab showed NiceGUI's default icon.

**Asked.** *"can u also change the favicon to a vives logo"*.

**Changed.** The tab now shows VIVES' own favicon: the red smile from the logo, the same icon vives.be uses (16, 32 and 48 pixels). The full logo with its text is unreadable at that size, and the brand guide doesn't allow changing the logo, so the official icon is used as it is.

**Where.** `frontend/src/pmp_frontend/static/favicon.ico`, set in `main.py`.

### R17. Navigation as a menu on the left (2026-11-19)

**Before.** Every screen, **My account**, the User's name and **Log out** stood in one long row in the header next to the logo. For the Superuser that row was full: eleven items plus the name and Log out.

**Asked.** *"can we first fix the icons & text on top of the site? maybe make a hamburger style on the left side of the site so its all vertical not horizontal"* (with a screenshot of the Superuser's header).

**Changed.**
- The screens are now a white **menu on the left**, one under the other, each with its icon. The screen you're on, or one of its details pages (such as a Project), has a sand background and a red bar.
- **My account**, your name and **Log out** sit at the bottom of the menu.
- A **hamburger button** left of the logo opens and closes the menu. On a wide screen the menu starts open beside the page; on a phone it starts closed and opens over the page.
- The Unread badge and the red @ stay on the **Chat** / **Chats** item.
- During the forced password change, the menu holds only your name and Log out, as before.

**Where.** `frontend/src/pmp_frontend/theme.py` (`frame` takes `navigation`), `shell.py` (`navigation`, `_navigation_link`).

### R16. Short, centered GitHub and Trello links (2026-11-12)

**Before.** The GitHub repository card showed the whole URL (`https://github.com/ProjectManagementVives/ProjectManagmentPlatform`) against the left edge, and a long one ran outside the card. The Trello card showed the board's whole URL the same way.

**Asked.** *"make the URL nicer, its going outside the box, also maybe make it centered not left"* (with a screenshot of the GitHub repository card).

**Changed.**
- The GitHub link shows only **Organisation/Repository**, with the GitHub icon and an "opens in a new tab" icon.
- The Trello link reads **Open the board on Trello**, with the Trello icon.
- Both are **centered** in their card. A long name wraps inside the card instead of running out of it, with the icons staying next to the text.
- On a Project's page (Teachers, Superuser) and on the Students' **My project**.

**Where.** `frontend/src/pmp_frontend/theme.py` (`external_link`, `svg_icon`), `repos.py`, `trello.py`, `static/icons/github.svg` and `trello.svg` (Bootstrap Icons, MIT, like the footer icons).

### R15. Save buttons turn grey once saved (2026-11-12, #121)

**Before.** The **Save** buttons were always red and clickable, so after saving you couldn't tell whether your change had been stored, or whether you still had unsaved changes.

**Asked.** *"if we save a setting on our website, can u make it greyed out once saved? so people know it saved successfully, only make it bright again once we have it different than our saved"*.

**Changed.**
- The **Save** button is greyed out while the form shows exactly what is saved, and turns red as soon as a field differs. Changing a field back to the saved value greys it out again.
- After a successful save, the button turns grey. After a refused save (for example an invalid hashtag) it stays red, because nothing was stored.
- On the five forms that stay on the page after saving: **Social media** settings, **Weekly update** text, a **Project's** details, a **User's** details, and the **Repository name**. Save buttons in dialogs that close after saving are unchanged.

**Where.** `frontend/src/pmp_frontend/shell.py` (`SaveButton`), `social_page.py`, `projects_page.py`, `users_page.py`, `repos.py`.

### R14. Login page centered (2026-10-29, #108, PR #109)

**Before.** The login page's title, subtitle and **Log in** card stood against the left edge of the page, with empty space on the right.

**Asked.** *"verander de loginpagina ook aub, het staat links en niet in het midden, niet netjes"*.

**Changed.**
- The title, the subtitle and the **Log in** card (and the **Test login** card while it is on) are centered on the page, with some room above them.
- The **Log in** button fills the width of the card.

**Where.** `frontend/src/pmp_frontend/pages.py` (login page).

### R13. Tables fit the screen (2026-10-22, #89, PR #90)

**Before.** Page content was at most 896 px wide, and table cells never wrapped. The **Users** table (Name, Email, GitHub, Role, Programme, Year, Status) was wider than that, so on a laptop you had to **scroll to the right** to see Year and Status.

**Asked.** *"change users table so it fits the whole screen, we have to go to the right to view year and status good, make it autoscale"*.

**Changed.**
- **Wider pages:** the content of every page (and the footer) can now be up to 1280 px wide. Forms and cards keep their narrow width; tables and lists use the extra room.
- **Tables adapt to the screen:**
  - table cells wrap between words;
  - email addresses and GitHub names may break anywhere.

  Every table now fits without scrolling sideways. At 1366 px the Users table fits with one line per row. In an 800 px window it fits too: only the emails and GitHub names break over lines, and words stay whole.

**Where.** `frontend/src/pmp_frontend/theme.py` (`CONTENT_WIDTH`, `BREAK_ANYWHERE`, table CSS), `users_page.py`; test in `frontend/tests/test_navigation.py`.

### R12. Tidy the buttons on the Projects screen (2026-10-22, #81, PR #85)

**Before.** The Projects screen had the heading and **five buttons on one row**: "Create repos for all Projects", "Check all members", "Create Trello boards for all Projects", "Check all Trello members" and "New Project". On a normal screen they wrapped onto several lines and looked cluttered. On a Project's page, the status, the Archive and Delete buttons and the "Open for choice" switch were **loose under the title**, and in the Members card the "Add a Student" select and the "Add Member" button were on separate lines.

**Asked.** *"knoppen bij projects aanpassen, is niet mooi nu, ongeordend"*. You had already got these buttons, but found the layout unclear and crowded. Of the two layouts offered, the team chose **one menu per service**.

**Changed.**
- **Projects screen:** next to the heading there is now only **New Project** (red, with a + icon). Below it is one row with the **Active / Archived** filter on the left and two menu buttons on the right:
  - **GitHub ▾** holds "Create repos for all Projects" and "Check all members";
  - **Trello ▾** holds "Create Trello boards for all Projects" and "Check all Trello members".

  When GitHub or Trello isn't connected, its note ("GitHub isn't connected.") shows instead of the menu, as before.
- **A Project's page:** a new **Status** card holds:
  - a status badge (green *Active* or grey *Archived*);
  - the *Open for choice* switch;
  - **Archive / Restore** on the left and a flat red **Delete** on the right.
- **Members card:** the Student select and **Add Member** now sit on one row.
- Nothing changed in what the buttons do.

**Where.** `frontend/src/pmp_frontend/projects_page.py`, `repos.py`, `trello.py`; test `frontend/tests/test_archive.py`.

### R11. Add a Student to a Project they didn't choose (2026-10-22, #80, PR #84)

**Before.** On the **Top 3** screen, each Student card only had "Add to …" buttons for the three Projects in that Student's Top 3. A Student who hadn't chosen yet had no add option there at all. To put a Student in any other Project, a Teacher had to leave the Top 3 screen and open that Project's page.

**Asked.** *"studenten kunnen toevoegen aan projecten die ze niet gekozen hebben"*. When asked, the team confirmed this is a **new feature** for the Top 3 screen, not a rule to forbid it.

**Changed.** Every Student card on the Top 3 screen now has an **"Add to another Project"** select (you can type to search) and an **Add** button.
- The select lists every Active Project that isn't the Student's current Project and isn't already one of their Top 3 buttons.
- It is also shown for Students who haven't chosen yet.
- The usual Members rules apply: the maximum Team size, and a confirmation when the Student is a Member of another Project and would be moved.

**Where.** `frontend/src/pmp_frontend/top3_page.py`; tests in `frontend/tests/test_top3_overview.py`.

### R10. Footer links in the environment (2026-10-22, #79, PR #83)

**Before.** The footer's links (Instagram, TikTok, YouTube, LinkedIn, privacy policy) and the campus address were **written in the code** (`theme.py`). Changing a link meant changing the code and deploying again.

**Asked.** *"footer: dit moet in een environment zodat je de links makkelijk kan aanpassen"*.

**Changed.** The links and the address are now settings, read from the environment:
- the settings are `FOOTER_INSTAGRAM`, `FOOTER_TIKTOK`, `FOOTER_YOUTUBE`, `FOOTER_LINKEDIN`, `FOOTER_PRIVACY_URL` and `FOOTER_ADDRESS`;
- set them in `/opt/pmp/.env` on the VM and recreate the frontend (`docker compose up -d frontend`); no new release is needed;
- a setting that is left out (or left empty) keeps the VIVES default;
- `none` hides that link (or the address).

**Where.** `frontend/src/pmp_frontend/settings.py`, `theme.py`, `compose.yml`, `.env.example`; test in `frontend/tests/test_navigation.py`.

### R9. Icons in the footer (2026-10-15, follow-up to #76, PR #78)

**Before.** The footer from PR #77 showed the social links as **text only**: "Instagram", "TikTok", "YouTube", "LinkedIn".

**Asked.** Icons for the social media links.

**Changed.**
- Each link now has its own icon in front of the name.
- The icons are Bootstrap Icons (MIT licence), stored in the repo (`frontend/src/pmp_frontend/static/icons/`). They are placed inline, so they take the white text colour and nothing is loaded from another website.

**Where.** `frontend/src/pmp_frontend/theme.py`, `static/icons/`.

### R8. A footer on every page (2026-10-15, #76, PR #77)

**Before.** The pages had **no footer**. Below the content there was nothing.

**Asked.** A footer on every page (the login page too, but not in the daily email). It should have the official VIVES social links as on vives.be, the privacy policy, the Brugge campus address and a copyright line, in the house style.

**Changed.** A black footer with white text on every page:
- the Instagram, TikTok, YouTube and LinkedIn links of VIVES;
- the privacy policy;
- the address "VIVES Brugge Xaverianenstraat · Xaverianenstraat 10, 8200 Brugge";
- "© <year> VIVES. All rights reserved.".

Links open in a new tab.

**Where.** `theme.footer()` in `frontend/src/pmp_frontend/theme.py`.

### R7. The daily email without a link to the bare IP address (2026-10-15, PR #75)

**Before.** The 08:30 daily email (#71) ended with a link to `https://10.20.10.33`. The first real email landed in Gmail's **spam** folder, and a link to a bare IP address is one of the things spam filters distrust.

**Asked.** After the real try, the team wanted the email out of spam.

**Changed.**
- While `SITE_URL` is an IP address, the email says "Open the Project Management Platform to see your planning." **without a link**.
- As soon as VIVES IT gives the site a hostname and `SITE_URL` is changed, the link comes back automatically.

**Where.** `backend/src/pmp_backend/services/daily_email.py` (and its tests).

### R6. Import Users from a CSV file, with generated passwords (2026-10-08, #56, PR #57)

**Before.**
- The Superuser created Users **one by one** in the "New User" dialog.
- They **typed a Temporary password** for each User themselves.
- "Reset password" also asked for a password to be typed.

**Asked.** The team asked for this outside the GitHub spec. They wanted to import a whole class at once, and the platform should make the passwords.

**Changed.**
- **Generated passwords:** the platform now generates every Temporary password itself: random, at least 12 characters, without look-alike characters (0/O/1/l).
  - "New User" and "Reset password" show the generated password **once**.
  - Only its hash is stored.
- **Import CSV** on the Users screen:
  - **Format:** one `Firstname,Lastname,email` per line (a header line and `;` as separator are allowed; UTF-8 with or without BOM; at most 1000 lines).
  - **Role, Programme and Year:** one Role for the whole file, and for Students one Programme and Year.
  - **Skipped lines:** wrong lines are skipped and listed with their line number and the reason.
  - **Passwords file:** afterwards the Superuser downloads `temporary-passwords.csv` **once**.

**Where.** `backend/src/pmp_backend/security.py`, `services/users.py`, `api/users.py`; `frontend/src/pmp_frontend/user_import.py`, `users_page.py`; `CONTEXT.md`.

### R5. Security hardening (2026-10-08, PR #42 and fix PR #43)

**Before.**
- **API:** Caddy forwarded **every** `/api/...` request to the backend, so the whole REST API could be reached from the network.
- **Headers:** there were no security headers.
- **Cookie:** the session cookie wasn't marked `Secure`.
- **Passwords:** you could try passwords as often as you liked.

**Asked.** The team asked for a security round before starting on the Top 3.

**Changed.**
- **Private API** (ADR 0006): only `/api/health` is reachable through Caddy; every other `/api/...` gives 404. The frontend talks to the backend inside the Docker network.
- **Security headers:** `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` and a strict `Permissions-Policy`; the `Server` header is removed.
- **Session cookie:** marked `Secure` and `SameSite=Lax`.
- **Login lockout:** after 5 wrong passwords for one email within 15 minutes, that email is locked for 15 minutes.
- **Certificate warning:** the team chose to keep it. A trusted certificate isn't possible for a private IP; we'll ask VIVES IT for a hostname.
- **Fix, PR #43:** after deploying, Caddy still ran with the old configuration. Deploy now restarts `caddy` and `backup`, so files they mount from the checkout are read again.

**Where.** `Caddyfile`, `compose.yml`, `backend/src/pmp_backend/services/auth.py`, `frontend/src/pmp_frontend/main.py`, `.github/workflows/deploy.yml`, `docs/adr/0006-only-the-frontend-is-public.md`.

### R4. A test login for the team (2026-10-08, PR #36)

**Before.** To test as a Superuser, a Teacher or a Student, you had to **type the email and password** of each account every time.

**Asked.** A quick way to log in as any User while testing.

**Changed.**
- With `DEV_LOGIN=true` in `.env`, the login page shows a **"Test login" card**: pick an active User and log in without a password, with a red warning.
- It is **off by default** and must be turned off before real Students use the site.

**Where.** `backend/src/pmp_backend/api/dev_login.py`, `frontend/src/pmp_frontend/pages.py`, `compose.yml`, `.env.example`.

### R3. Stay logged in after a deploy (2026-10-08, PR #33)

**Before.** **Every deploy logged everyone out.** The frontend kept the login token in a folder inside its container, and a deploy recreates the container.

**Asked.** The team reported it as a problem.

**Changed.**
- A named Docker volume `frontend-storage` now holds that folder, so logins survive a deploy.
- The very first deploy with the change logged everyone out once.

**Where.** `compose.yml`.

### R2. Post-MVP improvements from using the MVP (2026-10-01/08, spec #24, tickets #25–#29)

After the MVP went live, the team tried it and listed what bothered them. The list was turned into spec #24 in a grilling session (Q1–Q13). There are five changes in it.

**a. Navigation polish (#25, PR #30)**
- **Before:** clicking the VIVES logo did nothing; the navigation was plain text; the login page showed a technical "System status: Backend / Database online" card.
- **Asked:** the logo should go home, the menu should have icons, and the technical block should go.
- **Changed:**
  - the logo goes to your home screen (Users for the Superuser, Projects for a Teacher, My project for a Student). It is not a link on the login page or while a Temporary password must still be changed;
  - every navigation item has a black icon next to its label;
  - the System status card is gone.

**b. Programmes managed in the app (#26, PR #31)**
- **Before:** the list of Programmes (opleidingen) was **fixed in the code**; a new Programme needed a developer.
- **Asked:** the Superuser should manage it.
- **Changed:** a new Programmes screen: add, rename, and remove a Programme that no Student has (new `programmes` table, migration `0004`).

**c. Deleting Users (#27, PR #32)**
- **Before:** a User created by mistake (a typo, a duplicate) could only be **deactivated**, so it stayed visible forever.
- **Asked:** be able to delete such a User.
- **Changed:**
  - the Superuser can **delete** a Student or Teacher who isn't linked to anything (not a Member, not a Maker, not a Product Owner). Others still get "Deactivate them instead.";
  - the starting accounts from `logins.txt` are now only created when the database is empty, so a deleted starting account doesn't come back.

**d. Deleting Projects (#28, PR #34)**
- **Before:** a Project created by mistake could only be **archived**.
- **Asked:** be able to delete it.
- **Changed:** Teachers and the Superuser can delete an **Active** Project **without Members** (and without Makers).

**e. A cover photo per Project (#29, PR #35)**
- **Before:** Projects had **no picture**, so the screens were walls of text.
- **Asked:** a photo per Project.
- **Changed:** one cover photo per Project. It is shown on the Project's page, on My project and as a thumbnail in the Projects table, and it is included in the nightly backup (migration `0005`, volume `photos`).

### R1. One ticket at a time, PRs always against `main` (2026-10-08, process)

**Before.**
- **Stacked PRs:** tickets #40 and #41 were built as **stacked PRs** (#46 on top of #45, #47 on top of #46). When #45 was merged, the repo kept its branch, so #46 and #47 were merged into the feature branches instead of `main`. An extra PR #48 had to bring them to `main`.
- **Parallel agents:** the team also asked whether several tickets could be built at once by parallel agents.

**Asked / agreed.** Keep the README rule: one ticket at a time, and always open PRs against `main`.

**Changed.** Since then, every PR is opened against `main` and tickets are built one after the other.

---

## History by date

Newest first. "Live" means deployed to the VIVES VM by the Deploy workflow. "Migration" is the Alembic database version after that change.

### 2026-12-10

| | What | Issue | PR |
|---|---|---|---|
| Changed | **R20, Programme and Year removed:** no Programmes screen, no Programme/Year fields, filters or columns, "Made by" lists names only; VIVES login needs only the Role group, so Students without `programme`/`year` attributes in Authentik can log in; migration `0038` | #179 | #180 |
| Changed | **R21, Planning screen in day cards:** a calendar sheet per day (today in red), Meeting/Deadline tags, place and Project chips, earlier days folded away | | #183 |
| Changed | **R22, Students' own Planning tab:** their Project's planning in the same day cards, read-only; no planning card on My project any more | | #184 |
| Changed | **R23, popup for empty required fields** on Post (photo/video, title, caption, who can see it on TikTok) and on the slideshow's Post | | #185 |
| Changed | **R24, Scheduled posts in day cards** like Planning: counts, To post today, every channel per day, published photo grid | | #186 |
| Fixed | **R24 follow-up:** long titles in Published lately ran into the next tile; now they break inside the tile, at most two lines, the whole title on hover | | #188 |
| Added | **Slideshow demo buttons** (only with `DEMO_TOOLS=true`): *Make the slideshow now* on Post suggestions puts this week's Weekly slideshow together from the Posted suggestions without waiting for the Slideshow cut-off (one still in Review is made again); *Send now (demo)* on Scheduled posts sends a Posted slideshow to the TikTok inbox within a minute | | #189 |
| Changed | **R25, TikTok videos to the inbox:** a switch under Also on TikTok sends the video to the TikTok app's inbox to add sound or music there; it waits on To post today until Posted (Alembic `0039`) | | #190 |
| Changed | **R26, Goes to line:** above Post it says where the post goes (Instagram, + TikTok, + the TikTok inbox; the slideshow: the TikTok inbox) | | #191 |
| Changed | **R27:** bigger Scheduled posts buttons, Send now / Publish now once (refused while on its way), the last failure shown on the row, a clear message when the TikTok app is too old for the inbox | | #192 |
| Changed | **R28, Clients' Planning tab:** the followed Projects' deadlines and meetings in day cards, no planning card on a followed Project's page | | #193 |
| Fixed | The Weekly slideshow's photos are sent to TikTok fitted in 1080 x 1920 (TikTok refused phone photos with *picture_size_check_failed*) | | #194 |
| Changed | **R29, dd/mm/yyyy:** every date field reads day first with a calendar to pick from, whatever the browser's language | | #198 |
| Changed | **R30, 24-hour times:** every time field reads hh:mm with a 24-hour clock to pick from | | #199 |
| Changed | **R31:** a thumbnail on Scheduled posts opens the photo or video big | | #200 |
| Changed | **R32, Edit a Scheduled post:** title and caption, keeping the Posting time; TikTok inbox videos say to paste the caption | | #201 |
| Fixed | **R33:** missing spaces after full stops and commas in the AI's text are put back; the AI is asked for normal spacing | | #202 |
| Fixed | **R34, security:** protected files are never kept by the browser (a removed Client saw a cached Chat photo); every route checked; a test guards that every new route needs a login | | #203 |
| Fixed | **R35, security audit:** Guest rows end when someone joins the team or follows the Project (migration `0040`); Edit can't lose to a post being sent; R33 keeps *www.VIVES.be*; no off-site link after login; notifications count only your own Chats | | #206 |
| Fixed | **R36:** the AI's extra emoji (more than 2) are dropped instead of refusing the whole answer | | #207 |
| Fixed | **Test:** the archived-chat tests (backend and frontend) compare the deletion day in Belgian time, so CI no longer fails between midnight in Belgium and midnight UTC | | #208, #209 |
| Changed | **R37:** the Demo card's buttons line up on the right, one line each, under the text on a phone | | |
| Docs | **Reproducible documentation for the final deliverable:** a new README landing page with screenshots, quick start and an index of every document; `docs/installation.md` (local run, tests, a fresh server with the self-hosted runner, every setting, every account, troubleshooting), `docs/user-guide.md` (per Role), `docs/architecture.md` (block and deployment diagrams like the course guide's Appendix A) and `docs/development-process.md`; `.env.example` gained `SITE_URL`, `BACKUP_PATH`, `COMPOSE_FILE`, `VAPID_*` and `DEMO_TOOLS`; stale Test login, Programme and bare-IP references fixed in `authentik.md`, `backups.md`, `tiktok.md` and ADR 0001/0006 | | #187 |

### 2026-12-03

| | What | Issue | PR |
|---|---|---|---|
| Docs | **`docs/handover.md` brought up to date for VIVES IT:** a short swap recipe for every external credential (edit `.env`, recreate, how to check it works, revoke the old one), VIVES' nginx ingress and hostname, TikTok **Connect again** to swap the account, swapping the Authentik connection while VIVES login is on, what was cleaned up on 2026-12-03, and the checklist ticked where done | | |
| New | **Promo video** (`Media/promo.mp4`, 2 min 39 s, English subtitles; made slower on 2026-12-03 for people who don't know the project: the site at near real time instead of 1.5 times as fast, every subtitle readable, a card on who uses the platform and a label naming each of the five parts): the real site recorded locally with a demo set (create a Project, Planning, a Weekly update with the Quality check's real numbers, the AI's Post suggestion and Review, Chat), then 55 s on how the team built it: one feature (the Quality check) followed through Discovery, Spec, Tickets, Implement, Pull request, CI and Deploy with its real spec #110, tickets, pull request #120 and runs, and what stays written down; `Media/extras/` holds the scripts that record and assemble it and the CC0 demo photos (`Media/extras/README.md`) | | |
| Fix | **The Project photo is centered** in a card wider than the photo (a Client's Project page showed it against the left edge); `photos.show_photo` | | |
| Fix | **R19, the two columns stood under each other:** the row was a flex container, and Quasar's `.flex` wraps, so two half-width columns plus the gap didn't fit on one line. Now a grid (`COLUMNS_GRID`), and every card fills its column, so both columns are equally wide. Checked with a screenshot this time | R19 | |
| New | **Web Push:** Chat messages and TikTok alerts now also reach a browser without an open tab (while the browser runs), per browser that allowed notifications; never to the author, never for the Chat open in a visible tab; the open tabs no longer show them themselves then; a gone browser is forgotten, logging out removes this browser; `/sw.js` (no-store, Cloudflare caches), `pmp-vapid-keys` prints the server's key pair for `.env` (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`); without keys nothing changes; My account's test notification goes through push; migration `0037` | #171 | |
| Change | **R19:** the Project page centered in two columns, the Chat as an icon with the Unread count next to the title (also for Clients) | R19 | |
| Fix | **During a Deploy you saw the old password login:** a page that can't reach the backend sent you to the login page, which then fell back to the password form. Now the login page says "The platform is being updated, one moment", tries again every 3 seconds and brings you back to your page, still logged in; the password form only shows while VIVES login is really off | | |
| Removed | **The Test login** (`DEV_LOGIN`, `api/dev_login.py`, the card on the login page): with VIVES login it had no use and was a risk | | |
| New | **My account → Send a test notification:** shows one notification at once, to tell a blocked browser or Windows/Mac setting apart from the platform. Also fixes the flaky `test_log_out_returns_to_login` (it logged out while the Users page was loading) | | |
| New | **TikTok alerts for staff:** while the Weekly slideshow waits for Review or for its song (TikTok inbox, To post today), every Teacher and the Superuser get a red count on Post suggestions or Scheduled posts, a **TikTok** banner on Planning and a browser notification once per state; **My account** gets the switch **TikTok alerts** (staff, on by default); `/api/notifications` returns them as `tiktok`; no email fallback (browser notifications work, #148); no migration | #151 | |
| Fix | **VIVES login gave a 500:** Authentik takes about 2 seconds per answer, and `/auth/callback` waited for the backend before sending the page, past NiceGUI's 3-second limit. The page now shows a spinner and finishes the login after it is sent. The backend logs why a VIVES login was refused. Since authentik 2025.10 the default `email` mapping marks every address as unverified, which the platform refused. Now an unverified email is accepted for a new account and for someone who logged in before (by Authentik's id). It never links an existing account found by email: that is refused. `docs/authentik.md` explains the optional verified `email` mapping | #164 | #167 |

### 2026-11-26

| | What | Issue | PR |
|---|---|---|---|
| New | Spec #160 (grilling Q1-Q31): **VIVES login** through Authentik for every Role; `CONTEXT.md` terms VIVES login, Role group, Setup test, Break-glass link; ADR 0011 | #160 | #159 |
| New | **VIVES login, the login itself:** a **Log in with VIVES** button (only when set up) sends the browser to Authentik (OpenID Connect, PKCE) and back to `/auth/callback`; the backend exchanges the code, checks the ID token (keys, issuer, audience, nonce, expiry) and finds the User by Authentik's id or email, or creates them: name and email from Authentik, the Role from exactly one Role group (`pmp-superusers`, `pmp-teachers`, `pmp-students`, `pmp-clients`), a Student's Programme (added to the list when new) and Year from attributes; refused with the reason for no or several groups, a missing Programme or Year, a deactivated User or a Role change while the old Role has links; settings `AUTHENTIK_ISSUER_URL`, `AUTHENTIK_CLIENT_ID`, `AUTHENTIK_CLIENT_SECRET`; password login still works until #163; migration `0035` | #161 | #165 |
| New | **VIVES login screen and switched-on mode:** the Superuser's **VIVES login** screen shows the redirect URI to copy into Authentik, takes the Issuer URL, Client ID and Client secret (stored, never shown again; `AUTHENTIK_*` in `.env` wins) and the group and attribute names, **Check the connection**, a **Setup test** (one login through Authentik showing what came back and the Role it gives; nobody created) and **Switch on**, only after a Setup test with the current settings that gave the Superuser Role. Switched on: the login page shows only Log in with VIVES, password login, change password, the Test login (`DEV_LOGIN`), New user, Import CSV and Reset password are gone, name, email, Programme and Year are read-only; on the VM `pmp-break-glass` prints a one-time Superuser login link (15 minutes, once, logged) and `pmp-vives-login-off` switches it off; `docs/authentik.md` is VIVES' Superuser's guide; migration `0036` | #162, #163 | #166 |
| New | Spec #145 (grilling Q1-Q35): **TikTok** (Also on TikTok videos, the Weekly slideshow through the TikTok inbox with a Song check, TikTok alerts) and **browser notifications** for Chat messages; `CONTEXT.md` terms Also on TikTok, Slideshow cut-off, TikTok inbox, Song check, TikTok alert, Browser notification | #145 | #144 |
| New | **Connect TikTok:** on **Social media** the Superuser clicks Connect TikTok, logs in on TikTok and pastes the address TikTok opens; the account's tokens are kept in the database (never shown) and refreshed before the 24-hour access token runs out, a failed refresh or an expired connection shows a notice; new settings for TikTok's Posting times (videos Mon–Fri 17:00), the Weekly slideshow (Fri 18:00) and its cut-off (Fri 12:00); settings `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REDIRECT_URI` (see `docs/tiktok.md`); migration `0030` | #146 | #153 |
| New | **Also on TikTok:** in Review, a suggestion with a video gets the tick **Also on TikTok** with TikTok's own choices (who can see it, without a default; comments, Duet, Stitch; the Music Usage Confirmation); Post then also puts the video in TikTok's line (Mon–Fri 17:00, never the same Project twice in a row) with the same text; at its Posting time the video is uploaded to TikTok (Direct Post), tried again once after 10 minutes, then moved to **To post today** (TikTok videos: download video, copy caption, Posted); each Channel is pulled back on its own; Scheduled posts shows TikTok's lines; the team's Weekly update shows "Also on TikTok"; before TikTok's audit the account must be private (see `docs/tiktok.md`); migration `0031` | #147 | #154 |
| New | **Browser notifications for Chat messages:** every logged-in page looks once a minute for new messages of others in the User's own Chats (the ones the Unread badge counts) and shows them as a Windows/Mac notification, "<name> in <Project>: <first 100 characters>" ("@ " in front when it mentions them), never for the Chat open in a visible tab and never twice across tabs; clicking it opens the Chat; **My account** gets **Allow notifications in this browser** and the switch **Chat notifications** (on by default); works on the VM's own certificate (checked in the user's browser); migration `0032` | #148 | #155 |
| Changed | The browser tab shows the VIVES favicon (the red smile, R18); fixed a test of the Instagram line that failed when it ran in the 10 minutes before 12:00 or 19:00 | – | #156 |
| New | **Weekly slideshow, put together and reviewed:** at the Slideshow cut-off (Fri 12:00) the platform puts TikTok's Weekly slideshow together from every Project Posted that week (per Project a different photo than on Instagram when it has one, more photos until 4, never one twice, at most 35, none without photos) and the AI writes its title (max 90) and caption from the Projects' titles; a **Weekly slideshow** card at the top of Post suggestions lets any Teacher or the Superuser move, swap and remove photos, edit or write the text, Generate again or Refuse; migration `0033` | #149 | #157 |
| New | **Posting the Weekly slideshow:** **Post** waits for its Posting time (Fri 18:00) or goes out within a minute when that has passed, **Pull back** until then, not Posted by the next cut-off means dropped ("Not posted in time"); once the site is public and TikTok connected it goes to the account's **TikTok inbox** through Publish links (song chosen in the app), otherwise to **To post today** with **Download photos** (zip in order) and **Copy caption**; **Posted** needs the **Song check**; Scheduled posts gets the Weekly slideshow lines, the team's Weekly update says "In the Weekly slideshow of <date>", the clean-up keeps its photos; TikTok's URL-prefix verification file via `TIKTOK_VERIFICATION_FILE`/`_CONTENT`; also a slow-CI fix in `test_programmes.py`; migration `0034` | #150 | #158 |

### 2026-11-19

| | What | Issue | PR |
|---|---|---|---|
| Changed | Navigation as a menu on the left with a hamburger button (R17) | – | #129 |
| New | **4-month clean-up and outcomes for the team:** once a day, the photos and videos that were never posted are deleted from Upload weeks that closed more than 4 months ago (122 days); posted ones stay, and so do the Media of a post still Scheduled or To post today; the week keeps its text and outcome and says the media were removed; the Students' **Weekly update** page shows each earlier week's outcome: waiting for Review, scheduled on a date, published, posted by hand on a date, not posted with the reason, or no Post suggestion; migration `0026` | #118 | #130 |
| New | **Automatic publishing on Instagram:** at its Posting time a Scheduled post is published on the team's Instagram account: the video as a Reel (uploaded directly), a photo as a photo post through a Publish link (a random code for one photo, valid 1 hour or until published; Caddy forwards only `/social/<code>`, the backend serves it only with `PUBLIC_MEDIA_URL`); a failure is tried once more 10 minutes later, then the post moves to To post today with the reason; the long-lived token is stored in the database (never shown) and refreshed a week before it expires, a failed refresh shows a notice; Scheduled posts lists the last published posts with **View on Instagram**, and the team's earlier weeks link to their post; expired Publish links go in the daily clean-up; settings `INSTAGRAM_TOKEN`, `INSTAGRAM_ACCOUNT_ID`, `PUBLIC_MEDIA_URL` (see `docs/instagram.md`); migration `0027` | #117 | #131 |
| New | Spec #132 (grilling Q1-Q25): **Clients**, people outside VIVES who follow Projects (watch and chat only); `CONTEXT.md` terms Client, Organisation, Client Product Owner | #132 | #137 |
| New | **Clients: the Role and the Superuser's screens:** the Superuser creates Clients (alone or by CSV import) with an optional **Organisation**, filters the Users screen on Client and edits the Organisation; a Client logs in, changes the Temporary password and lands on **My projects** (empty until they are linked, #134); Clients have no GitHub username and no Daily email, and every staff and Student screen refuses them; migration `0028` | #133 | #138 |
| Changed | **Instagram with Unified login:** Meta gives new apps a token for graph.facebook.com that never expires; `INSTAGRAM_API_URL` and `INSTAGRAM_REFRESH_URL` are now passed by Compose, an empty refresh URL means no refresh; `docs/instagram.md` has the team app's setup; real try: a test Reel published on @vivesbruggepx6 | #117 | #139 |
| New | Terms of Service and Privacy Policy pages (`docs/legal/`) for the team's TikTok developer app | - | #140 |
| New | **Clients follow Projects:** a **Clients** section on a Project's page where staff add and remove Clients and give one the **Client Product Owner** label (only a label); a Client's **My projects** lists the Projects they follow (Archived ones separately) and opens a read-only page: photo, description, Product Owner, Members (names only), Clients, the GitHub repository link and the planning; Members see their Clients on My project, Students see the Clients' Organisation on Open-for-choice Projects; a Client with links can only be deactivated; deleting a Project removes its links; migration `0029` | #134 | #141 |
| New | **Weekly updates for Clients:** a Client's read-only Project page shows every Weekly update of that Project, the open week included, with its text, photos and video (no Post suggestions or outcomes); the Consent tick now also covers showing the Media to the Project's Clients | #135 | |
| New | **Clients in the Chat:** a Project's Clients are Chat people (whole history, Unread badge, @mentions, Seen by), shown as "Jan Peeters (Barco)" and as Client or Client Product Owner in the people list; a **Chat** item for Clients; they can't leave, add Guests or delete other people's messages; unlinking or archiving ends their access, their messages stay | #136 | |

### 2026-11-12: Social media posts (spec #110)

| | What | Issue | PR |
|---|---|---|---|
| New | Spec #110 (grilling Q1–Q26): Weekly updates with photos and a video, AI Post suggestions from the school's LLM, Review, Posting times on Instagram; `CONTEXT.md` "Social media" terms, ADR 0009 (school LLM, fixed inputs) and ADR 0010 (short-lived public media links) | #110 | – |
| New | **Upload deadline + Weekly update:** the Superuser's **Social media** screen (Upload deadline weekday + time, Instagram Posting times, Fixed hashtags); Members' **Weekly update** item and page (one text per Project per Upload week, any Member edits until the deadline, then locked; earlier weeks listed); Weekly updates card on a Project's page; a new deadline moves the open week; `.gitignore` also ignores key and credential files; migration `0020` | #111 | #119 |
| New | **Photos with the Quality check and Consent tick:** up to 5 photos per Weekly update (JPG, PNG or HEIC, at most 15 MB, short side at least 1080 px), only after ticking that everyone recognisable agrees; blurry, too dark, overexposed or too small photos are refused at once with a reason (no AI; thresholds tuned on real photos); stored as a JPEG of at most 2160 px, turned upright, without location or other metadata; Members remove them until the deadline; thumbnails for the team and on the Project's page; volume `social-media` (backup follows in #113); migration `0021` | #112 | #120 |
| New | **Video, weekly backup, disk warning:** one video per Weekly update (MP4 or MOV, at most 200 MB and 90 s; checked only on type, length and size), prepared in the background into an Instagram-friendly 1080p H.264/AAC copy and a small copy for the AI ("Preparing the video…" until ready; the original is deleted; a restart picks up where it stopped); ffmpeg comes with the `imageio-ffmpeg` package; the `social-media` volume is archived every Sunday night and after each deploy (2 newest kept) and the restore test compares it with the `weekly_media` rows; staff see a warning when the disk is more than 80% full, and the Superuser sees disk use on the Social media screen; migration `0022`; fixed the flaky My project photo test | #113 | #122 |
| Changed | Save buttons grey once saved, red again after a change (R15) | #121 | #123 |
| Fixed | **Trello "Bad member type":** Check members failed for every Project whose Product Owner has no Trello account yet, because Trello refuses *admin* for such an email; the Product Owner is now invited as a normal member and made admin by a later Check members once they have an account and accepted | – | #124 |
| Changed | Short, centered GitHub and Trello links (R16) | – | #125 |
| New | **AI Post suggestions:** at 07:00 on the Upload deadline's weekday, a week after an Upload week closed, the school's LLM (`qwen3.8-27b`, ADR 0009) writes a suggestion for every Active Project with a Weekly update and a usable photo or video: a Dutch title and caption with the Fixed hashtags, the chosen medium with a ranking, and a "why"; it gets only the Project title, the update text, the 3 best photos (1600 px) and the video's small copy, through a strict JSON schema, and every answer is checked (lengths, hashtags, emoji, media) before it is stored; 3 tries 20 minutes apart, then "The AI couldn't make a suggestion"; read-only **Post suggestions** screen for Teachers and the Superuser; settings `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`; migration `0023` | #114 | #126 |
| New | **Review of Post suggestions:** on **Post suggestions** ("Only my Projects" on for Teachers), staff edit the title and caption (same rules as the AI: at most 80 characters, the Fixed hashtags plus 1–3, at most 2 emoji), pick another photo or the video, **Refuse** with an optional reason (no post for that Project that week; the team sees the reason under its earlier weeks), **Generate again** (the AI answers within a minute or two), or write the post themselves when the AI couldn't; who reviewed last and when is shown; migration `0024` | #115 | #127 |
| New | **Post, Scheduled posts, To post today:** **Post** on a reviewed suggestion (only with everything saved) puts it in Instagram's line: it gets the next free Posting time at least 10 minutes away, in the order posts were Posted, never the same Project twice in a row; the new **Scheduled posts** screen shows the line with **Pull back** (back to Review, the others move up) and, on top, **To post today**: posts whose Posting time has come, with **Download media**, **Copy caption** (title as first line) and **Posted** (who and when; the medium is kept as posted); archiving a Project doesn't cancel its post; migration `0025` | #116 | #128 |

### 2026-10-29: Project chat, continued (spec #91)

| | What | Issue | PR |
|---|---|---|---|
| New | **Chat photos and files:** up to 5 per message, 10 MB each, programs refused; photos as thumbnails that open full size, other files as downloads with their size; a message may be files only; volume `chat-files`, in the nightly backup and the restore test; migration `0016` | #94 | #102 |
| New | Weekly scrum notes of the team in `Scrum/scrum.md` (newest week on top) | – | #103 |
| New | **Chat edit, delete and reply:** edit your own messages ("(edited)"), delete them ("This message was deleted.", files go too); Teachers and the Superuser delete any message; reply with a quote that scrolls to the original; edits and deletions appear live (open chats poll `since` a revision); migration `0017` | #95 | #104 |
| New | **Chat reactions and @mentions:** 👍 ❤️ 😂 😮 😢 🎉 on any message (count, names on hover, click to take yours back); typing @ suggests the chat people and @team; a mentioned person sees the message highlighted and a red @ marker on the Chat item and the Chats screen until read; staff who only read along can't be mentioned; live in open chats; links in messages are now underlined; migration `0018` | #96 | #105 |
| New | **Chat: "is typing…", "Seen by" and search:** "Anna is typing…" for 5 s after the last keystroke (kept in the backend's memory); "Seen by N" on your own messages with the names on click (chat people only), updating live; search a chat's text and file names with From and Files only, a result scrolls to its message; open chats now poll `GET .../chat/updates` | #97 | #106 |
| New | **Chat lifecycle:** an Archived Project's chat is read-only and only Teachers and the Superuser read it, with "This chat will be deleted on <date>"; a daily background job deletes the messages and files 6 months after archiving; restoring before then keeps the history; deleting a User keeps their messages as "Deleted user"; migration `0019` (`projects.archived_at`, set to the migration day for Projects already archived). **Spec #91 complete.** | #98 | #107 |
| Changed | Login page centered, full-width Log in button (R14) | #108 | #109 |

### 2026-10-22: Project chat (spec #91)

Grilling Q1–Q22 with the team, spec #91 and tickets #92–#98. Built one ticket at a time.

| | What | Issue | PR |
|---|---|---|---|
| New | **Chat basics:** one chat per Project (Members, Product Owner; every Teacher and the Superuser can also read and write), text messages with clickable links, new messages within ~2 s (ADR 0008), Unread badge on the Chat / Chats item, Chats screen, Chat button on a Project's page; migration `0014` | #92 | #99 |
| Fixed | The restore test after a Deploy failed when the site wrote meanwhile (first seen after #99, with the new chat in use): it now compares with the row counts taken just before and after the dump, and backs up again (max 3 times) when they differ | – | #100 |
| New | **Chat Guests:** the Product Owner, a Teacher or the Superuser adds any active User to a chat (People list, Add Guest, Remove); Guests can leave; "Only my chats" on the Chats screen (on by default); a Teacher's badge also counts chats where they are a Guest; Students in several chats get a list; migration `0015` | #93 | #101 |

### 2026-10-22: team change requests

| | What | Issue | PR |
|---|---|---|---|
| Changed | Footer links and address from the environment (`FOOTER_*`) | #79 | #83 |
| New | Top 3 screen: add a Student to a Project outside their Top 3 | #80 | #84 |
| Changed | Tables fit the screen: wider pages (1280 px), cells wrap, emails break (R13) | #89 | #90 |
| Changed | Projects screen: GitHub ▾ / Trello ▾ menus; Status card on a Project's page | #81 | #85 |
| New | This changelog (`docs/CHANGELOG.md`) | #82 | #86 |
| Fixed | "Create Trello boards for all Projects" said *The server cannot be reached*: the frontend waited only 5 s. The four actions for all Projects now wait up to 5 minutes and show a spinning "Working…" notification (found in the team's dummy test) | #87 | #88 |

### 2026-10-15: deadlines, meetings, daily email, footer (spec #68, #76)

**Spec #68 Deadlines and meeting times, with a daily email at 08:30** (grilling Q1–Q17).

| | What | Issue | PR |
|---|---|---|---|
| New | Deadlines for one or all Active Projects, the **Planning** screen (upcoming by day, "Only my Projects"), the **Today** banner; migration `0011` | #69 | #72 |
| New | One-off **meetings** and one **weekly slot** per Project with skipped dates; migration `0012` | #70 | #73 |
| New | The **daily email** at 08:30 Belgian time (once a day, catch-up until 18:00), a switch on My account; migration `0013`; live since 14:47 via the team Gmail | #71 | #74 |
| Fixed | Daily email: no link to the bare IP address (spam) | – | #75 |
| New | Footer with VIVES socials, privacy policy, address and copyright | #76 | #77 |
| Changed | Footer icons for the social links | #76 | #78 |

**Spec #61 Trello boards** (grilling Q1–Q16, ADR 0007: one free Trello Workspace per Project).

| | What | Issue | PR |
|---|---|---|---|
| New | Trello settings (`TRELLO_API_KEY`, `TRELLO_TOKEN`), **Create Trello boards for all Projects** (private board with lists Backlog / To do / Doing / Review / Done); migration `0010` | #62 | #65 |
| Fixed | Trello's "Member already invited" counts as already on the board | #62 | #65 |
| New | Trello **Check members**, statuses per person, the Students' view on My project | #63 | #66 |
| New | Boards follow archive (closed), restore (reopened) and rename; deleting a Project with a board is refused | #64 | #67 |

**Spec #49 GitHub repositories, finished.**

| | What | Issue | PR |
|---|---|---|---|
| New | Students see their repository and their next step; archive/restore follows on GitHub (warning instead of failing); deleting a Project with a repository is refused | #53 | #60 |

### 2026-10-08: delete, photos, hardening, Top 3, GitHub, CSV import

**Spec #24 Post-MVP improvements, finished** (see R2).

| | What | Issue | PR |
|---|---|---|---|
| New | Superuser deletes Users without links; seeding only on an empty database | #27 | #32 |
| Fixed | Logins survive deploys (`frontend-storage` volume) | – | #33 |
| New | Delete Active Projects without Members | #28 | #34 |
| New | Project cover photo, included in the backup; migration `0005` | #29 | #35 |

**Tools and security.**

| | What | Issue | PR |
|---|---|---|---|
| New | Test login (`DEV_LOGIN`) | – | #36 |
| Changed | Hardening: private API, security headers, Secure cookie, login lockout (ADR 0006) | – | #42 |
| Fixed | Deploy restarts Caddy and backup so mounted files reload | – | #43 |

**Spec #37 Top 3: Students choose their Projects each semester** (grilling Q1–Q23).

| | What | Issue | PR |
|---|---|---|---|
| New | **Open for choice** per Project and the **Top 3 round** with a deadline (Belgian time); migration `0006` | #38 | #44 |
| New | Students submit their Top 3 (final once submitted) | #39 | #45 |
| New | Top 3 overview for Teachers (filters, summary per Project) and reset | #40 | #46 → #48 |
| New | Assign Members straight from the Top 3s; the Members select shows the rank | #41 | #47 → #48 |

**Spec #49 GitHub repositories** (grilling Q1–Q21).

| | What | Issue | PR |
|---|---|---|---|
| New | GitHub usernames; **My account** page (replaces Change password); migration `0007` | #50 | #54 |
| Fixed | Test helpers wait longer (CI was slower) | – | #55 |
| New | CSV import and generated Temporary passwords (team request, see R6) | #56 | #57 |
| New | Repository names, **Create repos for all Projects**; migration `0008` | #51 | #58 |
| New | **Check members** (invite, change rights, remove who left) and repository status; migration `0009` | #52 | #59 |

### 2026-10-01: discovery, the MVP and the first improvements

**Discovery.**

| | What | Issue | PR |
|---|---|---|---|
| New | Repository, README, agent skills config (issue tracker, triage labels, domain docs) | – | #1 |
| New | MVP discovery (Q1–Q32): `CONTEXT.md` glossary, ADR 0001–0004, `docs/coding-standards.md` | – | #2 |

**Spec #3 MVP: accounts, Projects and Members, deployed via CI/CD.**

| | What | Issue | PR |
|---|---|---|---|
| New | Walking skeleton: VIVES start page, CI, Deploy to the VM via the self-hosted runner; old "library" project removed | #4 | #14 |
| New | Starting accounts, login, logout, forced password change | #5 | #15 |
| New | Superuser creates Teachers and Students | #6 | #16 |
| New | Teachers create and edit Projects | #7 | #17 |
| New | Superuser edits, deactivates, reactivates and resets Users | #8 | #18 |
| New | Teachers add, move and remove Members (Team size, move confirmation) | #9 | #19 |
| New | Archive and restore Projects; Members saved as **Makers** ("Made by") | #10 | #20 |
| New | Members overview with filters | #11 | #21 |
| New | My project for Students | #12 | #22 |
| New | Nightly database backups with a restore test after every deploy (ADR 0005) | #13 | #23 |

**Spec #24 Post-MVP improvements, started** (see R2).

| | What | Issue | PR |
|---|---|---|---|
| Changed | Navigation polish: logo link, icons, no system status | #25 | #30 |
| New | Superuser manages Programmes; migration `0004` | #26 | #31 |

**Code review fixes.** Most MVP tickets got a code review before merging, and the fixes were committed in the same PR. They were improvements to the code, not changes the team asked for:

| PR | Fixes |
|---|---|
| #15 | the Role in the login token; a missing `logins.txt` no longer breaks the deploy; dropped a password rule the spec didn't ask for |
| #16 | readable validation errors instead of "Something went wrong."; one place for the Student-only Programme/Year rule; duplicate email gives 409 |
| #17 | `ProjectStatus` enum; one error handler; only a real duplicate title says "already exists" |
| #18 | Project queries kept in the project service; separate deactivate/reactivate calls |
| #19 | row locks so Team size and moves can't be skipped by two clicks at once; shared helpers |
| #20 | Members locked while archiving; Makers wording in `CONTEXT.md` |
| #22, #35 | small review fixes for My project and the cover photo |

---

## All commits

Every commit on `main`, oldest first.
- **Author** is the git author; the work was done with Claude Code (co-author line in each commit).
- **Merge commits** ("Merge pull request #N") show which teammate merged the PR.
- **Pending:** the change requests of 2026-10-22 (PRs #83, #84, #85 and this changelog) are added to `main` when they are merged.

| # | Commit | Date (UTC+2) | Author | Message |
|---|---|---|---|---|
| 1 | [`e5d45c1`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/e5d45c1) | 2026-10-01 08:44 | Ocean Dekeyser | chore: initialize repository with README |
| 2 | [`fa00e5d`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/fa00e5d) | 2026-10-01 08:48 | finn6698 | Update README.md |
| 3 | [`5dff20d`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/5dff20d) | 2026-10-01 08:49 | Delmar Ramcic | Update README.md |
| 4 | [`4d991e6`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/4d991e6) | 2026-10-01 09:45 | Ocean | chore: add agent skills config (issue tracker, triage labels, domain docs) (#1) |
| 5 | [`026988e`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/026988e) | 2026-10-01 10:59 | finn6698 | Add files via upload |
| 6 | [`8b77ab7`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/8b77ab7) | 2026-10-01 11:02 | Ocean | docs: record MVP discovery (glossary, ADRs, coding standards) (#2) |
| 7 | [`259895a`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/259895a) | 2026-10-01 11:31 | Ocean | feat: walking skeleton with CI/CD to the VM (#14) |
| 8 | [`0187554`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/0187554) | 2026-10-01 12:57 | Ocean Dekeyser | Add login, starting accounts and forced password change (#5) |
| 9 | [`345bca0`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/345bca0) | 2026-10-01 12:59 | Ocean Dekeyser | Address review of #5: Role in token, non-fatal logins file |
| 10 | [`7ba02bc`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/7ba02bc) | 2026-10-01 13:02 | finn6698 | Merge pull request #15 from vives-project-xp/feat/login |
| 11 | [`d39a590`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/d39a590) | 2026-10-01 13:14 | Ocean Dekeyser | Superuser lists and creates Teachers and Students (#6) |
| 12 | [`108bd6f`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/108bd6f) | 2026-10-01 13:16 | Ocean Dekeyser | Address review of #6: readable validation errors, one User constructor |
| 13 | [`27ab0e8`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/27ab0e8) | 2026-10-01 13:20 | Delmar Ramcic | Merge pull request #16 from vives-project-xp/feat/users |
| 14 | [`9d4ec4b`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/9d4ec4b) | 2026-10-01 13:32 | Ocean Dekeyser | Teachers create and edit Projects (#7) |
| 15 | [`43c42bf`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/43c42bf) | 2026-10-01 13:34 | Ocean Dekeyser | Address review of #7: ProjectStatus, one error handler |
| 16 | [`4ac4197`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/4ac4197) | 2026-10-01 13:35 | Delmar Ramcic | Merge pull request #17 from vives-project-xp/feat/projects |
| 17 | [`93c3d46`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/93c3d46) | 2026-10-01 13:45 | Ocean Dekeyser | Superuser edits, deactivates, reactivates and resets Users (#8) |
| 18 | [`d9ba6f1`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/d9ba6f1) | 2026-10-01 13:48 | Ocean Dekeyser | Address review of #8: keep Project queries in the project service |
| 19 | [`31a36c8`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/31a36c8) | 2026-10-01 13:50 | Delmar Ramcic | Merge pull request #18 from vives-project-xp/feat/manage-users |
| 20 | [`5ed13f3`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/5ed13f3) | 2026-10-01 14:02 | Ocean Dekeyser | Teachers add, move and remove Members (#9) |
| 21 | [`b1aafc7`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/b1aafc7) | 2026-10-01 14:06 | Ocean Dekeyser | Address review of #9: lock Team size edits, shared helpers |
| 22 | [`1972268`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/1972268) | 2026-10-01 14:08 | finn6698 | Merge pull request #19 from vives-project-xp/feat/members |
| 23 | [`5dcdb7c`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/5dcdb7c) | 2026-10-01 14:21 | Ocean Dekeyser | Teachers archive and restore Projects; Makers (#10) |
| 24 | [`898fc60`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/898fc60) | 2026-10-01 14:24 | Ocean Dekeyser | Address review of #10: lock Members while archiving, Makers wording |
| 25 | [`f1b4c1a`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/f1b4c1a) | 2026-10-01 14:26 | finn6698 | Merge pull request #20 from vives-project-xp/feat/archive |
| 26 | [`802ae7a`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/802ae7a) | 2026-10-01 14:43 | Ocean | Members overview with filters (#11) (#21) |
| 27 | [`34029de`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/34029de) | 2026-10-01 14:51 | Ocean Dekeyser | My project for Students (#12) |
| 28 | [`2a17546`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/2a17546) | 2026-10-01 14:51 | Ocean Dekeyser | Review fixes for My project |
| 29 | [`39b47aa`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/39b47aa) | 2026-10-01 14:54 | Delmar Ramcic | Merge pull request #22 from vives-project-xp/feat/my-project |
| 30 | [`9909d5e`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/9909d5e) | 2026-10-01 15:04 | Ocean Dekeyser | Nightly database backups (#13) |
| 31 | [`d894370`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/d894370) | 2026-10-01 15:09 | finn6698 | Merge pull request #23 from vives-project-xp/feat/nightly-backups |
| 32 | [`0486037`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/0486037) | 2026-10-01 15:27 | Ocean Dekeyser | Navigation polish: logo link, navigation icons, no system status (#25) |
| 33 | [`63fd11c`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/63fd11c) | 2026-10-01 15:30 | finn6698 | Merge pull request #30 from vives-project-xp/feat/navigation-polish |
| 34 | [`ec83377`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/ec83377) | 2026-10-01 15:43 | Ocean Dekeyser | Superuser manages Programmes (#26) |
| 35 | [`95e03b5`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/95e03b5) | 2026-10-01 15:45 | Delmar Ramcic | Merge pull request #31 from vives-project-xp/feat/programmes |
| 36 | [`e56a6f0`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/e56a6f0) | 2026-10-08 08:45 | Ocean Dekeyser | Superuser deletes Users without links (#27) |
| 37 | [`80e3859`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/80e3859) | 2026-10-08 08:49 | finn6698 | Merge pull request #32 from vives-project-xp/feat/delete-users |
| 38 | [`152fc5b`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/152fc5b) | 2026-10-08 08:58 | Ocean Dekeyser | Keep logins across deploys |
| 39 | [`9112402`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/9112402) | 2026-10-08 09:00 | Delmar Ramcic | Merge pull request #33 from vives-project-xp/fix/keep-logins-on-deploy |
| 40 | [`ddb4a9e`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/ddb4a9e) | 2026-10-08 09:07 | Ocean Dekeyser | Delete Active Projects without Members (#28) |
| 41 | [`ec17d88`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/ec17d88) | 2026-10-08 09:10 | Delmar Ramcic | Merge pull request #34 from vives-project-xp/feat/delete-projects |
| 42 | [`7a1b42e`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/7a1b42e) | 2026-10-08 09:25 | Ocean Dekeyser | Project cover photo, including backup (#29) |
| 43 | [`d7e12f5`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/d7e12f5) | 2026-10-08 09:30 | Ocean Dekeyser | Photo review fixes (#29) |
| 44 | [`0e48fdf`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/0e48fdf) | 2026-10-08 09:33 | Delmar Ramcic | Merge pull request #35 from vives-project-xp/feat/project-photos |
| 45 | [`13f69d9`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/13f69d9) | 2026-10-08 09:54 | Ocean | Test login: pick a User on the login page (DEV_LOGIN) (#36) |
| 46 | [`016ec5b`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/016ec5b) | 2026-10-08 10:43 | Ocean Dekeyser | Harden the site: private API, security headers, Secure cookie, login lockout |
| 47 | [`5fa3c91`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/5fa3c91) | 2026-10-08 10:52 | Delmar Ramcic | Merge pull request #42 from vives-project-xp/feat/hardening |
| 48 | [`8843986`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/8843986) | 2026-10-08 11:03 | Ocean | Deploy: recreate Caddy and backup so mounted files reload (#43) |
| 49 | [`42d183a`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/42d183a) | 2026-10-08 11:30 | Ocean | Open for choice and the Top 3 round (#38) (#44) |
| 50 | [`fafedb5`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/fafedb5) | 2026-10-08 11:44 | Ocean Dekeyser | Students submit their Top 3 (#39) |
| 51 | [`a382649`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/a382649) | 2026-10-08 12:50 | Delmar Ramcic | Merge pull request #45 from vives-project-xp/feat/submit-top3 |
| 52 | [`9f909cb`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/9f909cb) | 2026-10-08 12:51 | Ocean Dekeyser | Top 3 overview and reset (#40) |
| 53 | [`455a553`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/455a553) | 2026-10-08 13:10 | Ocean | Assign Members from the Top 3s (#41) (#47) |
| 54 | [`45d42cd`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/45d42cd) | 2026-10-08 13:14 | Delmar Ramcic | Merge pull request #48 from vives-project-xp/feat/top3-overview |
| 55 | [`d4ee865`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/d4ee865) | 2026-10-08 14:12 | Ocean | GitHub usernames and My account (#50) (#54) |
| 56 | [`e3451c5`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/e3451c5) | 2026-10-08 14:17 | Ocean Dekeyser | Test helper: wait longer for the created-Project notification |
| 57 | [`20d2e89`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/20d2e89) | 2026-10-08 14:17 | Ocean Dekeyser | Test helper: also wait longer for the password change page |
| 58 | [`5e7bc77`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/5e7bc77) | 2026-10-08 14:27 | Delmar Ramcic | Merge pull request #55 from vives-project-xp/fix/create-project-helper-wait |
| 59 | [`02ee9b8`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/02ee9b8) | 2026-10-08 14:41 | Ocean | Import Users from a CSV file, with generated Temporary passwords (#56) (#57) |
| 60 | [`20442e1`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/20442e1) | 2026-10-08 15:04 | Ocean Dekeyser | Repository names and Create repos for all Projects (#51) |
| 61 | [`d840eca`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/d840eca) | 2026-10-08 15:11 | finn6698 | Merge pull request #58 from vives-project-xp/feat/create-repos |
| 62 | [`371bc73`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/371bc73) | 2026-10-08 15:28 | Ocean Dekeyser | Check members and repository status (#52) |
| 63 | [`c80e8ec`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/c80e8ec) | 2026-10-08 15:34 | Delmar Ramcic | Merge pull request #59 from vives-project-xp/feat/check-members |
| 64 | [`2d21316`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/2d21316) | 2026-10-15 08:32 | Ocean | Students' repository view, archiving repositories and delete refusal (#53) (#60) |
| 65 | [`046fae7`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/046fae7) | 2026-10-15 09:21 | Ocean Dekeyser | Trello settings and 'Create Trello boards for all Projects' (#62) |
| 66 | [`ebb4bf7`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/ebb4bf7) | 2026-10-15 09:24 | Ocean Dekeyser | Treat Trello's 'Member already invited' as already on the board (#62) |
| 67 | [`1cd5cbd`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/1cd5cbd) | 2026-10-15 09:29 | Delmar Ramcic | Merge pull request #65 from vives-project-xp/feat/trello-boards |
| 68 | [`acc29cb`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/acc29cb) | 2026-10-15 09:46 | Ocean | Trello Check members, statuses and the Students' view (#63) (#66) |
| 69 | [`617aa95`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/617aa95) | 2026-10-15 09:54 | Ocean Dekeyser | Trello boards follow archive, restore and rename; delete refusal (#64) |
| 70 | [`656c102`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/656c102) | 2026-10-15 10:01 | Delmar Ramcic | Merge pull request #67 from vives-project-xp/feat/trello-lifecycle |
| 71 | [`1d8aff1`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/1d8aff1) | 2026-10-15 13:32 | Ocean Dekeyser | Deadlines for one or all Projects, the Planning screen and the Today banner (#69) |
| 72 | [`cd11e02`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/cd11e02) | 2026-10-15 13:36 | Delmar Ramcic | Merge pull request #72 from vives-project-xp/feat/deadlines |
| 73 | [`4120df8`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/4120df8) | 2026-10-15 13:52 | Ocean Dekeyser | Meetings: one-off meetings and the weekly slot with skipped dates (#70) |
| 74 | [`98c897c`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/98c897c) | 2026-10-15 14:02 | Delmar Ramcic | Merge pull request #73 from vives-project-xp/feat/meetings |
| 75 | [`d3a1c02`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/d3a1c02) | 2026-10-15 14:22 | Ocean | The daily email at 08:30 and the switch on My account (#71) (#74) |
| 76 | [`4f0491f`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/4f0491f) | 2026-10-15 15:01 | Ocean Dekeyser | Daily email: no link to the site's bare IP address |
| 77 | [`974bb1b`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/974bb1b) | 2026-10-15 15:25 | finn6698 | Merge pull request #75 from vives-project-xp/fix/daily-email-no-ip-link |
| 78 | [`74ce500`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/74ce500) | 2026-10-15 15:40 | Ocean | Footer with VIVES socials, address and copyright (#76) (#77) |
| 79 | [`37735ee`](https://github.com/vives-project-xp/ProjectManagementPlatform/commit/37735ee) | 2026-10-15 15:56 | Ocean | Footer: icons for the social media links (#76) (#78) |

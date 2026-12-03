# Project Management Platform

A web application for VIVES Project Experience in which staff set up and follow up student projects, and students take part in them.

## Language

### People

**User**:
Anyone with a login on the platform. Every User has exactly one Role. Once VIVES login is on, people exist only in Authentik: the platform's User appears automatically at their first login, and their name, email, Role (and a Student's Programme and Year) follow Authentik at every login.
_Avoid_: Account, member (for people without a Project)

**Role**:
The platform-wide kind of User: Superuser, Teacher, Student or Client. Once VIVES login is on it comes from the User's Role group in Authentik.
_Avoid_: Permission level, user type

**Superuser**:
The only User who edits, deactivates and deletes other Users; before VIVES login is on also the one who creates them and resets their passwords. The Superuser can never be deleted.
_Avoid_: Admin

**VIVES login**:
Logging in through VIVES' Authentik (OpenID Connect) with "Log in with VIVES", for every Role. Set up by the Superuser on the VIVES login screen and switched on after a successful Setup test; once on there is no password login on the site at all (only the Break-glass link) and no Test login, and it can only be switched off on the VM.
_Avoid_: SSO, Authentik login, single sign-on (in the UI)

**Role group**:
One of the four Authentik groups that give a Role: `pmp-superusers`, `pmp-teachers`, `pmp-students`, `pmp-clients` (names can be changed). A login with none or more than one of them is refused, as is a Role change while the old Role still has links (a Member, a Product Owner of Projects, a Client linked to Projects).
_Avoid_: Authentik role, permission group

**Setup test**:
The Superuser's trial login on the VIVES login screen before switching it on: it shows what Authentik sent (email, name, groups, Programme, Year) and the Role it gives; switching on needs one that gave the Superuser Role, so nobody locks themselves out.
_Avoid_: Test login (the password-less login for testing, DEV_LOGIN; removed on 2026-12-03)

**Break-glass link**:
A one-time login link for a Superuser, printed by a command on the VM, valid 15 minutes and usable once, for when Authentik fails; every use is logged. The only way in without VIVES login once it is on.
_Avoid_: Backdoor, admin password, emergency login

**Teacher**:
A VIVES staff member who creates and manages Projects.
_Avoid_: Coach, docent, lecturer

**Student**:
A User who can work in a Project, described by their Programme and Year.
_Avoid_: Pupil, participant

**Client**:
A User from outside VIVES (a company, a lab, another department) who follows one or more Projects the teams build for them: they see those Projects read-only (including their Weekly updates and repository link) and talk in their Chats, but have no rights to change anything. Created only by the Superuser (once VIVES login is on: invited into Authentik and in `pmp-clients`); linked to Projects by any Teacher or the Superuser. Never a Project's Product Owner on the platform. "Guest access" to the platform means Clients.
_Avoid_: Customer, sponsor, external, guest (that is a Chat Guest)

**Organisation**:
The optional name of a Client's company or institution, shown next to their name (e.g. "Jan Peeters (Barco)"), also to Students choosing their Top 3.
_Avoid_: Company (alone), employer

**Deactivated User**:
A User who can no longer log in but is kept, together with their links to Projects. The way to retire a User who is linked to a Project.
_Avoid_: Removed user

**Deleted User**:
A Student or Teacher removed for good by the Superuser, typically one created by mistake. Only possible while the User is not linked to any Project: not a Member, not in any Makers, and not the Product Owner of any Project (Active or Archived); otherwise they are deactivated instead. Their session ends at once and their email is free again.
_Avoid_: Deactivated user (that User is kept)

**GitHub username**:
The GitHub account a User saved, confirmed by its profile picture and name and stored as GitHub spells it. One account belongs to one User (ignoring case). It decides who gets access to a Project repository.
_Avoid_: GitHub login, GitHub handle, GitHub account (for the saved name)

**Temporary password**:
A password the platform generates (different for every User) when the Superuser creates, imports or resets a User, shown to the Superuser only once; the User must replace it at their next login. Starting accounts use the one from `logins.txt`. Only while VIVES login is off.
_Avoid_: Default password, reset code

**Starting account**:
One of the three Users (one per Role) created from the deployment's `logins.txt` the first time the backend starts, never overwritten afterwards; its password from that file counts as a Temporary password. Starting accounts are only created while there are no Users at all, so editing or deleting one never brings the original back. The only sanctioned use of "account" for a User.
_Avoid_: Default user, seed user, admin account

### Projects

**Project**:
A piece of work a team of Students carries out for its Product Owner. A Teacher or the Superuser can delete an Active Project created by mistake while it has no Members and no Makers.
_Avoid_: Assignment, task

**Product Owner**:
The Teacher who owns a Project; every Project has exactly one, and one Teacher can be the Product Owner of many Projects.
_Avoid_: PO (in UI text), coach, project lead

**Client Product Owner**:
A label staff can give one of a Project's Clients: the person the team treats as product owner in the Scrum sense. Only a label: the Teacher stays the Project's Product Owner with all its rights, and the Client still only watches and chats.
_Avoid_: Product Owner (alone, for a Client), second Product Owner

**Member**:
A Student assigned to a Project. A Student is a Member of at most one Project at a time.
_Avoid_: Team member, participant

**Team size**:
The minimum and maximum number of Members a Project wants.
_Avoid_: Capacity, group size

**Archived Project**:
A finished Project, kept read-only for the history overview. Archiving frees its Students, and restoring it does not bring them back. It can never be deleted, nor can a restored Project that has Makers. It is never Open for choice: archiving switches that off. Its Project repository is archived on GitHub too (read-only), and unarchived when the Project is restored; likewise its Trello board is closed and reopened.
_Avoid_: Deleted project, closed project, historical project

**Project photo**:
The one optional cover photo of a Project (JPG or PNG, at most 5 MB), uploaded, replaced and removed by Teachers and the Superuser. Shown on the Project's details, as a thumbnail in the Projects table and on a Member's My project. An Archived Project keeps its photo, read-only; deleting a Project deletes its photo.
_Avoid_: Image, picture, logo, avatar

**Open for choice**:
An Active Project that a Teacher or the Superuser has marked so that Students can pick it in their Top 3. Off for a new Project; switched off when the Project is archived.
_Avoid_: Visible, published, available

**Top 3**:
A Student's ranked choice of 3 different Projects that are Open for choice (fewer when fewer are open), submitted once during the Top 3 round and final after that; only a Teacher or the Superuser can reset it. Only Students without a Project submit one; Teachers form the teams from them. A chosen Project that is later deleted, archived or closed for choice shows as "no longer available".
_Avoid_: Preference, wish list, vote

**Top 3 round**:
The one period, ending at a deadline in Belgian time, in which Students submit their Top 3. A Teacher or the Superuser opens it, moves the deadline, closes it early or reopens it; every Top 3 is kept. Starting a new Top 3 round (each semester) clears every Top 3.
_Avoid_: Election, vote, enrolment period

**Project repository**:
The public GitHub repository of a Project, in the organisation the platform is connected to; created completely empty by "Create repos for all Projects" for every Active Project with Members. Its name is suggested from the title (`SmartGreenhouse`) and can be changed until it exists; renaming the Project doesn't rename it. A Project that has one can't be deleted, only archived.
_Avoid_: Repo (in UI text), GitHub project, code base

**Trello board**:
The private Trello board of a Project, alone in a Trello Workspace of its own (ADR 0007), both named after the Project's title and owned by the platform's dedicated Trello account. Created by "Create Trello boards for all Projects" for every Active Project with Members, with the lists Backlog, To do, Doing, Review and Done. Its Members join as normal members and its Product Owner as admin, invited by their platform email; someone without a Trello account with that email stays invited until they sign up. The board and its Workspace follow the Project's title; a Project with a board can't be deleted, only archived.
_Avoid_: Trello project, task board, Kanban (for the platform itself)

**Check members**:
Bringing a Project repository's access in line with the Project: active Members with a GitHub username get write access and the Product Owner admin access (GitHub sends them an invitation to accept); expired invitations are sent again; people the platform knows (a User's GitHub username, or an account the platform itself invited there) who no longer belong lose their access. Accounts the platform doesn't know, such as coaches added by hand, are never touched. Runs right after a repository is created, per Project, or for all repositories at once. For a Trello board it works the same way by platform email: active Members join as normal members and the Product Owner as admin; members the platform added who no longer belong (including the old member after a User's email changed) are removed; members it didn't add and the owner account are never touched; the board and its Workspace get the Project's title again.
_Avoid_: Sync, refresh access

**Daily email**:
The one email a User gets at 08:30 Belgian time on a day with Deadlines or Meetings for them (including their Weekly slot, unless that date is skipped): active Members and the Product Owner of Active Projects only, never the Superuser. Sent once a day, catching up until 18:00 when the site was down; switched off per User on My account (on by default).
_Avoid_: Notification, reminder, digest

**Deadline**:
A moment something is due, in Belgian time: for one Project (set by a Teacher or the Superuser on its page) or for every Active Project (on the Planning screen), never for Archived ones. It has a title and an optional description but no "done" state; tasks belong in Trello. Today's deadlines are shown in the Today banner; past ones are greyed under "Earlier". An Archived Project keeps its own deadlines, read-only.
_Avoid_: Due date, task, milestone

**Meeting**:
A one-off meeting of a Project's team: a date, a start and end time in Belgian time, a place (a room, or a link to an online meeting) and an optional note. Planned by a Teacher or the Superuser; an Archived Project keeps its Meetings, read-only.
_Avoid_: Appointment, event, session

**Weekly slot**:
A Project's one fixed weekly meeting: a weekday, a start and end time in Belgian time, and a place. Single dates can be skipped (holidays); clearing it stops it (e.g. during exams). Its meetings of the coming seven days show alongside the Deadlines and Meetings; an Archived Project has none.
_Avoid_: Recurring meeting, standup, timetable

**Chat**:
A Project's one group chat (spec #91): short messages of its Chat people, shown oldest first, with new ones appearing within seconds. Every Teacher and the Superuser can also read and write in every Chat without being one of its Chat people. An Archived Project's Chat is read-only and only Teachers and the Superuser still read it; its messages and files are deleted 6 months after archiving (restoring the Project before then brings it back with its history). Deleting a Project deletes its Chat; a deleted User's messages stay as "Deleted user".
_Avoid_: Forum, channel, conversation, group

**Chat file**:
A photo or other file attached to a Chat message: up to 5 per message, 10 MB each, never a program (.exe, .bat, .sh, .apk, …). Photos (JPG, PNG, WebP, GIF) show as thumbnails that open full size; other files are downloads with their name and size. Only people who can read the Chat get them; they are in the nightly backup, and deleting the Project deletes them.
_Avoid_: Attachment, upload, media

**Reply**:
A Chat message that answers another one in the same Chat; it shows a quote of the original (its author and first line) that scrolls to it when clicked.
_Avoid_: Thread, quote-reply

**Mention**:
"@First Last" of one of a Chat's Chat people, or "@team" for all its Members, in a Chat message (typing @ suggests them). The mentioned person sees the message highlighted, and the Chat gets a red @ marker (navigation and Chats screen) until they have read past it. Teachers and the Superuser who only read along can't be mentioned; there are no emails.
_Avoid_: Tag, ping, notification

**Reaction**:
One of six emoji (👍 ❤️ 😂 😮 😢 🎉) a User adds to a Chat message, shown with a count and, on hover, the names; several per person, and clicking your own takes it back.
_Avoid_: Like, emoji vote

**Seen by**:
On a User's own Chat message, how many of the Chat people have read up to it, with their names on click. Teachers and the Superuser who only read along don't count.
_Avoid_: Read receipts, viewed by

**Deleted message**:
A Chat message removed by its author, or by a Teacher or the Superuser (moderation): its text and files are gone, but it stays in the Chat as "This message was deleted.", and so do quotes of it. Authors can also edit their own messages, shown "(edited)".
_Avoid_: Removed message, hidden message

**Chat people**:
Whom a Project's Chat is for: its Members, its Product Owner, its Clients and its Guests. Only they count for the Unread badge; a Member who is removed or moved loses access to the Chat at once, and a new Member sees its whole history.
_Avoid_: Participants, chat members

**Guest**:
Any active User added to a Project's Chat on top of its team, by the Product Owner, a Teacher or the Superuser (never by Members). A Guest reads the whole history and writes like the team, can leave, and can be removed by the same staff; archiving the Project ends their access.
_Avoid_: Visitor, external member, invitee

**Unread**:
The messages of others in a Chat after the last one a User has seen; opening the Chat reads them. The Chat item in the navigation shows how many there are in the User's own Chats (for a Teacher: those where they are one of the Chat people).
_Avoid_: New messages, notifications

**Browser notification**:
A Windows/Mac notification the platform shows through the browser after a one-time "Allow notifications", while a tab of the site is open (also minimised or in the background). For every new message of others in the User's own Chats (the ones the Unread badge counts), except while that Chat is open in a visible tab: "<name> in <Project title>: <first 100 characters>", "@ " in front when it mentions them; clicking it opens the Chat. Switched off per User on My account ("Chat notifications", on by default); there are never chat emails. TikTok alerts use it too. Since #171 it comes as a **Web Push** when the server has VAPID keys: then it also arrives without an open tab (while the browser runs), per browser that allowed notifications, and that browser's tabs no longer show it themselves.
_Avoid_: Push notification, notification (alone)

**Makers**:
The permanent record of the Students (name, Programme, Year) who were Members of a Project when it was archived. Nobody is ever removed from it: archiving a restored Project again only adds the new Members (a Student already listed is not added twice). Shown as "Made by".
_Avoid_: History, former members, credits

**Programme**:
The VIVES study programme a Student is enrolled in, picked from the list the Superuser manages. Renaming a Programme renames it for every User, but not in Makers; a Programme can only be removed while no User has it.
_Avoid_: Course, study course, opleiding

**Year**:
Where a Student stands in their Programme: 1, 2, 3, or International for exchange students who belong to no year.
_Avoid_: Level, grade

### Social media

**Upload deadline**:
The weekday and time, in Belgian time, at which every Project's Weekly update closes; set by the Superuser, the same for all Projects.
_Avoid_: Due date, Deadline (that is a Project's own)

**Upload week**:
The period from one Upload deadline to the next. Each Project has at most one Weekly update per Upload week.
_Avoid_: Sprint, Week (alone)

**Weekly update**:
What a Project's team did in one Upload week: a text and its Media, written and edited by any Member until the Upload deadline, then locked. The input for that week's Post suggestion.
_Avoid_: Report, log, progress post

**Media**:
The photos (at most 5) and video (at most 1) of a Weekly update. Photos: JPG, PNG or HEIC, at most 15 MB, short side at least 1080 px. Video: MP4 or MOV, at most 200 MB and 90 seconds. Only uploaded after the Consent tick; Members can remove and replace them until the Upload deadline. Media that were never posted are deleted 4 months after their Upload week; posted Media are kept. They belong to the Project, so they stay when the uploader is deleted ("Deleted user").
_Avoid_: Chat file, attachment, Project photo (that is the cover)

**Consent tick**:
The confirmation, at every upload, that everyone recognisable in the Media agrees to being shown to the Project's Clients and posted on VIVES social media. Without it nothing is uploaded.
_Avoid_: Permission, GDPR checkbox

**Quality check**:
The check, without AI, that refuses a photo at upload when it is blurry, too dark, overexposed or too small, with a reason the Student can act on; there is no override, and refused photos don't count towards the 5. A video is only checked on its length and size.
_Avoid_: AI check, filter, moderation

**Post suggestion**:
What the AI proposes for one Project's Weekly update: a title (at most 80 characters), a Dutch caption (at most about 1,000 characters, the Fixed hashtags plus 1–3 that fit), the chosen medium with a ranking of the others, and a short "why" for the reviewer. Made at 07:00 on the Upload deadline's weekday, a week after the Upload week closed, for every Active Project with a Weekly update and at least one usable medium. Staff can click "Generate again", or write it themselves when the AI couldn't make one. It never names Students.
_Avoid_: Draft, AI post, proposal

**Fixed hashtags**:
The hashtags every caption carries (`#VIVEShogeschool #ElektronicaICT`), editable by the Superuser.
_Avoid_: Default tags

**Review**:
A Teacher or the Superuser (usually the Project's Product Owner) checking a Post suggestion: they can edit the title and caption and pick another medium, tick Also on TikTok, then Post or Refuse it. A Refused suggestion means no post for that Project that Upload week; the reason, if given, is shown to the team, as is the outcome. The Weekly slideshow has its own Review, by any Teacher or the Superuser.
_Avoid_: Approval, moderation

**Post** (the action):
Accepting a reviewed Post suggestion (or the Weekly slideshow): it becomes a Scheduled post at the next free Posting time of its Channel. There is no "post right now", except for a Weekly slideshow Posted after its Posting time, which goes out within a minute.
_Avoid_: Publish (for the reviewer's click), approve

**Scheduled post**:
An accepted Post suggestion (on Instagram, and on TikTok when Also on TikTok is ticked) or Weekly slideshow waiting for its Posting time. Each Channel's post has its own time and state: staff can pull it back until it is published, without touching the other Channel's. Publishing is tried again once 10 minutes later; if that fails too, it moves to the To post today list. Archiving the Project doesn't cancel it.
_Avoid_: Queue item, planned post

**Channel**:
A VIVES social media account the platform publishes to: Instagram (a photo post or a Reel per Project) and TikTok (the Weekly slideshow, and a Project's video when Also on TikTok is ticked). Each Channel has its own Posting times and order. One photo is never used twice on the same Channel; the same photo may appear on both.
_Avoid_: Platform, network, account (alone)

**Posting time**:
A moment at which a Channel publishes at most one Scheduled post, in Belgian time and set by the Superuser: Instagram 12:00 and 19:00 Monday–Friday; TikTok videos 17:00 Monday–Friday; the Weekly slideshow Friday 18:00. Scheduled posts go out oldest first, never the same Project twice in a row.
_Avoid_: Slot (that is a Weekly slot's meeting), timetable

**Also on TikTok**:
The tick in Review that also posts a Project's video on TikTok, with the same title and caption as Instagram; shown only when the Weekly update has a video, unticked by default. The reviewer then chooses who can see it (from TikTok's options, no default; only "Only me" until the TikTok audit) and whether comments (on by default), Duet and Stitch (off by default) are allowed.
_Avoid_: Cross-post, share to TikTok

**Weekly slideshow**:
TikTok's one photo post every Upload week, put together at the Slideshow cut-off from every Project whose Post suggestion was Posted (Also on TikTok plays no part): per Project a different photo than its Instagram post when it has one; more photos of the same Projects, in their ranking, until there are at least 4 (never one photo twice); at most 35; with what there is when fewer exist, and none only when there are no photos. The AI writes a title (at most 90 characters) and a Dutch caption from the Projects' titles; any Teacher or the Superuser reviews it (swap a photo, remove a Project, change the order, edit, Generate again, Write it yourself, Refuse). One not Posted by the next Slideshow cut-off is dropped ("Not posted in time"). It goes to the TikTok inbox, never straight online.
_Avoid_: Carousel, compilation

**Slideshow cut-off**:
The moment the Weekly slideshow is put together, set by the Superuser: Friday 12:00 Belgian time. Projects Posted later join only when staff click Generate again before Posting it.
_Avoid_: Deadline, Upload deadline (that is the Weekly update's)

**TikTok inbox**:
Where the platform sends the Weekly slideshow at its Posting time instead of posting it: a person opens the TikTok app, picks and listens to the song, and posts it there. In the platform it then shows "In the TikTok app: choose the song", and "Posted" only becomes clickable after the Song check.
_Avoid_: Drafts, upload queue

**Song check**:
The tick "I listened to the song and posted it in the TikTok app" that must be ticked before a Weekly slideshow can be marked Posted (from the TikTok inbox or To post today).
_Avoid_: Music approval

**To post today**:
The list of posts staff publish by hand (Download media, Copy caption, then "Posted"; for the Weekly slideshow, Download photos as one zip in order and the Song check), in three lines: Instagram, TikTok videos and the Weekly slideshow. It holds every post that can't be published automatically yet and any post whose publishing failed.
_Avoid_: Manual queue, backlog

**Publish link**:
A short-lived public address (`/social/<random code>`) to one Medium of one Scheduled post, from which the Channel downloads a photo while publishing (ADR 0010). It works for 1 hour or until that post is published, whichever comes first; videos (Reels, TikTok videos) are uploaded directly and need none.
_Avoid_: Share link, public URL

**TikTok alert**:
What staff get when the Weekly slideshow needs them: ready for Review (after the Slideshow cut-off), and waiting in the TikTok inbox or on To post today. A red count on the menu item where the step is done (Post suggestions for Review, Scheduled posts for the TikTok inbox and To post today), a banner on Planning and a Browser notification (once per state), until someone has done the step. No email: browser notifications work on the site's certificate (checked in #148). Every Teacher and the Superuser, switched off per User on My account (on by default).
_Avoid_: Reminder, Daily email (that is the planning's)

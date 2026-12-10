# User guide

How to use the Project Management Platform, per Role. Capitalised terms (Project, Member, Weekly update, …) mean exactly what [`CONTEXT.md`](../CONTEXT.md) says. The screenshots use made-up demo data.

- [Getting started (everyone)](#getting-started-everyone)
- [Teacher](#teacher)
- [Superuser](#superuser)
- [Student](#student)
- [Client](#client)
- [The Chat (everyone)](#the-chat-everyone)
- [A semester, step by step](#a-semester-step-by-step)

## Getting started (everyone)

### The four Roles

| Role | Who | Can |
|---|---|---|
| **Superuser** | The person who manages the platform | Everything a Teacher can, plus Users, the Social media settings and VIVES login |
| **Teacher** | Coaches; every Project's Product Owner is a Teacher | Create and manage Projects and teams, Top 3, planning, Chats, review and post social media content |
| **Student** | Students of Project Experience | Choose a Top 3, see their Project, write the Weekly update, see the planning, chat |
| **Client** | Someone outside VIVES the Project is built for | Follow their Projects read-only, see their planning and talk in their Chats |

### Logging in

Open the site and click **Log in with VIVES**: you log in with your usual VIVES account. Your platform account is made at your first login; your name, email and Role come from VIVES (Authentik), so ask the Superuser if your Role is wrong.

(On an installation without VIVES login, you log in with the email and Temporary password the Superuser gave you, and must choose your own password first.)

Your session lasts 8 hours. During an update of the platform the login page says "The platform is being updated, one moment" and brings you back to your page by itself.

### The menu

The menu on the left shows only the screens of your Role; on a small screen it opens with the ☰ button. At the bottom: **My account**, your name and **Log out**. A number next to **Chat(s)** is your Unread count; a red **@** means someone mentioned you.

Dates are typed as **dd/mm/yyyy** and times in **24 hours** (`17:00`); the calendar and clock icons next to a field let you pick them instead. All times are Belgian time.

### My account

- **GitHub username** (everyone except Clients): type your GitHub username and click **Check**; the platform shows the account's picture and name, then **Yes, save this account**. Needed to get access to your Project's repository.
- **Notifications**: **Allow notifications in this browser**, then **Send a test notification** to check it works. Switches: **Chat notifications**, and for staff **TikTok alerts**.
- **Daily email** (Teachers and Students): an email at 08:30 on days with Deadlines or Meetings for you. On by default.

## Teacher

Menu: **Projects · Members · Top 3 · Planning · Chats · Post suggestions · Scheduled posts**.

### Projects

The **Projects** screen lists the **Active** Projects; switch to **Archived** for the history. Click a row to open the Project.

- **New Project**: title, description (optional), Product Owner (a Teacher), minimum and maximum Team size → **Create**.
- **GitHub** menu: **Create repos for all Projects** (one empty public repository for every Active Project with Members) and **Check all members**.
- **Trello** menu: **Create Trello boards for all Projects** and **Check all Trello members**.

### A Project's page

![A Project's page](images/project-page.png)

Left column:

- **Status**: **Open for choice** (Students can pick it in their Top 3), **Archive** (its Members are saved as Makers, freed for other Projects, and the Project becomes read-only; its repository is archived and its Trello board closed), **Restore**, and **Delete** (only for a Project created by mistake: no Members, no Makers, no repository, no board).
- **Details**: title, description, Product Owner, Team size → **Save** (grey while nothing changed).
- **Members**: **Add a Student** → **Add Member**; **Remove**. A Student already in another Project is moved after you confirm.
- **Clients**: **Add Client**, **Remove**, and **Make Client Product Owner** (only a label: the Teacher stays the Product Owner).
- **Made by**: the Makers, once the Project was archived.

Right column:

- **Photo**: upload (JPG or PNG, at most 5 MB), replace or **Remove photo**.
- **GitHub repository**: the suggested **Repository name** (change it with **Save name** until the repository exists), the link, and **Check members**: Members get write access, the Product Owner admin; each person's status (invited, has access, no GitHub username, …) is listed.
- **Trello board**: the link and **Check members** (by platform email; someone without a Trello account stays invited until they sign up).
- **Planning**: **Add deadline** (title, date, time, description), **Add meeting** (date, from–until, place or meeting link, note), the **Weekly meeting** (weekday, from–until, place), **Skip a date** (e.g. a holiday) and **Clear weekly meeting**.
- **Weekly updates**: what the team wrote each Upload week, with its photos and video.

The chat icon next to the title opens the Project's Chat.

### Members

All Students with their Project. Tick **No Project yet** to see who still needs a team.

### Top 3

Students without a Project choose 3 Projects that are Open for choice; you form the teams from their choices.

1. Mark the Projects as **Open for choice** (on each Project's page).
2. On **Top 3**, set the **Deadline date** and **Deadline time (Belgian time)** of the Top 3 round. Students can now choose. **Close now** ends the round early.
3. **Students** lists every Student's Top 3 (tick **Hasn't chosen yet** to see who is missing). Click **Add to <Project>** to make them a Member of one of their choices, or **Add to another Project**. **Reset top 3** lets a Student choose again while the round is open.
4. **Per Project** shows how many Students put each Project 1st, 2nd and 3rd.
5. Next semester: **Start a new Top 3 round** clears every Top 3.

### Planning

![The Planning screen](images/planning.png)

Every upcoming Deadline and Meeting, a card per day, today first in red; past days are folded under **Earlier**. **Only my Projects** limits it to Projects you are the Product Owner of. **New deadline for all Projects** adds a Deadline to every Active Project (edit or delete it with the pencil and bin). **Weekly meetings** lists every Project's Weekly slot. A **TikTok** banner appears here when the Weekly slideshow needs someone.

Deadlines and Meetings of one Project are added on that Project's page.

### Chats

Every Project's Chat. **Only my chats** (on by default) shows the Chats where you are the Product Owner or a Guest; switch it off to see all. You can read, write and moderate every Chat. See [The Chat](#the-chat-everyone).

### Post suggestions

Every Upload week, the school's AI writes a **Post suggestion** for every Active Project that has a Weekly update with a usable photo or video, at 07:00 on the Upload deadline's weekday, a week after the week closed. **Only my Projects** is on by default.

![Reviewing a Post suggestion](images/post-suggestion.png)

For each suggestion (the **Review**):

1. Check the **photo or video to post** (best first; pick another one if you like), the **Title** (at most 80 characters) and the **Caption** (the Fixed hashtags plus 1–3 more, at most 2 emoji). "Why the AI chose this" explains its choice.
2. **Save** your changes.
3. With a video: tick **Also on TikTok** to post the video on TikTok too, and choose who can see it and whether comments, Duet and Stitch are allowed.
4. **Post**: it becomes a Scheduled post at the next free Posting time. Or **Refuse** (optionally with a reason the team sees: no post this week), or **Generate again** (a new suggestion within a minute or two). When the AI couldn't make one, write it yourself.

The **Weekly slideshow** card at the top is TikTok's photo post of the week, made from the Projects that were Posted: move, swap or remove photos, edit the text, **Generate again**, **Refuse** or **Post** it.

### Scheduled posts

- **To post today**: posts that must be published by hand (no automatic publishing set up, or it failed twice): **Download media**, **Copy caption**, post it in the Instagram or TikTok app, then **Posted**. For the Weekly slideshow: **Download photos** (a zip in order), **Copy caption**, post it with a song in the TikTok app, tick "I listened to the song and posted it in the TikTok app" (the Song check), then **Posted**.
- **Scheduled**: the line of posts with their Posting time; **Edit** changes the title and caption (the Posting time and photo stay), **Pull back** sends one back to Review. Click a thumbnail to see the photo or video big.
- A TikTok video sent to the inbox arrives **without text** (TikTok doesn't take text with a video): use **Copy caption** and paste it in the app.
- **Published**: the latest posts with **View on Instagram** / **View on TikTok**.
- Separate lines for **TikTok videos** and the **Weekly slideshow**. "In the TikTok app: choose the song" means the slideshow is waiting in the VIVES TikTok account's inbox.

## Superuser

Everything a Teacher can, plus: **Users · Social media · VIVES login** in the menu.

### Users

All Users; filter on **Role** and **Status** (Active / Deactivated). Click a row for the details:

- With VIVES login on, people appear after their first login; name and email come from VIVES login. You can set a Client's **Organisation**.
- **Deactivate** (can't log in, links to Projects kept) / **Reactivate**.
- **Delete User**: only when they aren't linked to any Project; otherwise deactivate them.
- Without VIVES login: **New user** and **Import CSV** (one `Firstname,Lastname,email` per line), each with a generated **Temporary password** shown once, and **Reset password**.

Roles are changed in Authentik (the Role groups), not on the platform.

### Social media (Superuser)

The settings for the Weekly updates and posting, the same for every Project:

- **Upload deadline**: the weekday and time (Belgian time) at which every Weekly update closes.
- **Instagram Posting times** and **TikTok Posting times**: when a Scheduled post goes out (at most one per time).
- **Fixed hashtags**: the hashtags every caption carries.
- **Weekly slideshow**: the cut-off (when it is put together) and its Posting time.
- **TikTok**: **Connect TikTok**: log in with the VIVES TikTok account, copy the address TikTok opens, paste it and click **Connect**. **Connect again** to swap the account or when the connection expired.
- **AI** and **Storage**: whether the AI is set up, and how full the server's disk is (staff get a warning above 80%).

### VIVES login

Connecting the platform to VIVES' Authentik and switching it on: see [`authentik.md`](authentik.md). Once on, the screen shows the connection; switching it off is only possible on the server.

### Demo tools

Only when the server has `DEMO_TOOLS=true` (temporary, for a live demo): **Make the AI suggestion now** and **Make the slideshow now** on Post suggestions make a Weekly update's Post suggestion or the Weekly slideshow at once, and **Publish now** / **Send now** on Scheduled posts publish a Scheduled post or send the slideshow at once, for Teachers and the Superuser. Each can be pressed once: while the post is on its way the button stays grey.

## Student

Menu: **My project · Weekly update · Planning · Chat** (Weekly update only once you are in a Project; Chat only once you have one).

### Before you have a Project: your Top 3

On **My project**:

1. Fill in your **GitHub username** (see [My account](#my-account)).
2. While the Top 3 round is open, look at the **Projects to choose from** (photo, description, Product Owner, Team size, who it is for).
3. Choose your 1st, 2nd and 3rd choice and click **Submit my top 3**. You can't change it afterwards (a Teacher can reset it while the round is open).

A Teacher then adds you to a Project.

### My project

Your Project's photo, description and Product Owner, your fellow Members and its Clients, and:

- **GitHub repository**: the link, and **Accept your invitation on GitHub** when you were invited (you need a saved GitHub username).
- **Trello board**: the link; if you have no Trello account with your platform email yet, sign up on Trello with that email to get access.

### Weekly update

![The Weekly update page](images/weekly-update.png)

What your team did this Upload week. Every Member can write and change it until the Upload deadline shown at the top; then it is locked.

1. Write **What did your team do this week?** and **Save**.
2. Tick the consent box (everyone recognisable agrees to be shown to the Project's Clients and on VIVES social media). Without it you can't upload.
3. **Upload photos**: up to 5, JPG, PNG or HEIC, at most 15 MB, the short side at least 1080 px. Blurry, too dark or overexposed photos are refused at once with the reason (the Quality check): take a better one.
4. **Upload a video**: one, MP4 or MOV, at most 200 MB and 90 seconds. "Preparing the video…" shows until it is ready.

**Earlier weeks** shows what happened to each week: waiting for Review, scheduled, published (with a link), posted by hand, in the Weekly slideshow, or not posted with the reason. Photos and videos that were never posted are deleted 4 months later.

### Planning

Your Project's Deadlines and Meetings in day cards, today first, with the Weekly meeting on top. Read-only. With the Daily email switched on you also get them by email at 08:30.

### Chat

Your Project's Chat, and Chats where you were added as a Guest. See [The Chat](#the-chat-everyone).

## Client

Menu: **My projects · Planning · Chat**.

- **My projects** lists the Projects you follow (Archived ones separately), once a Teacher has linked you. Open one to see, read-only: its photo, description, Product Owner, team, Clients, repository link and every Weekly update with its photos and video.
- **Planning** shows the deadlines and meetings of every Active Project you follow, a card per day (today in red), with each Project's weekly meeting on top.
- **Chat**: the Chats of your Projects. You can't leave them or add Guests.

## The Chat (everyone)

![A Chat](images/chat.png)

Every Project has one group Chat for its Members, Product Owner, Clients and Guests; every Teacher and the Superuser can also read and write in it.

- **Write a message…** and send it; attach up to 5 files of at most 10 MB each (photos show as thumbnails; programs are refused).
- Type **@** to mention someone, or **@team** for all Members.
- Each message's **⋮** menu: **Reply** (quotes the original), **Edit** and **Delete** your own messages. Teachers and the Superuser can delete any message.
- Add a reaction with the emoji button (👍 ❤️ 😂 😮 😢 🎉).
- Under your own messages: **Seen by** (or "Not seen yet").
- **Search**: by text or file name, **From** a person, **Files only**.
- **People**: who is in the Chat. The Product Owner, Teachers and the Superuser can **Add Guest** (any User) and **Remove** a Guest; a Guest can **Leave chat**.
- New messages appear within seconds. An Archived Project's Chat is read-only (staff only) and deleted 6 months after archiving.

## A semester, step by step

| When | Who | What |
|---|---|---|
| Before the start | Superuser | Check the Social media settings (Upload deadline, Posting times); everyone is in the right Authentik Role group |
| Week 1 | Teachers | Create the Projects (**New Project**), add a photo, mark them **Open for choice**, open the Top 3 round with a deadline |
| Week 1 | Students | Log in, save their GitHub username, submit their Top 3 |
| After the deadline | Teachers | Form the teams from the Top 3 overview; **Create repos for all Projects** and **Create Trello boards for all Projects**; link Clients |
| Every week | Teachers | Deadlines and Meetings on each Project's page (or for all Projects on Planning), a Weekly meeting |
| Every week | Students | The Weekly update with photos and a video before the Upload deadline |
| Every week | Teachers | Review the Post suggestions and the Weekly slideshow; publish what is on To post today |
| End of the semester | Teachers | **Archive** every Project (Members become Makers, repositories and boards are archived) |
| Next semester | Teachers | **Start a new Top 3 round** |

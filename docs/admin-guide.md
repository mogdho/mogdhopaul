# Using the admin at mogdhopaul.com/admin

The admin lets you change your photos, projects and text from your phone or computer.
Every save goes live on the site in about two minutes.

## 1. Make your GitHub key (once)

The key is how the admin proves it's you. Make it once, then paste it on each device you use.

1. On GitHub, open **Settings → Developer settings → Personal access tokens → Fine-grained tokens**
   (or go straight to <https://github.com/settings/personal-access-tokens/new>).
2. **Token name:** `mogdhopaul admin`. **Expiration:** the longest it offers.
3. **Repository access:** *Only select repositories* → `mogdho/mogdhopaul`.
4. **Permissions → Repository permissions:**
   - **Contents:** Read and write
   - **Actions:** Read-only
5. Click **Generate token** and copy it. GitHub shows it only once, so keep it somewhere safe
   (a password manager is ideal).

When the key expires, GitHub emails you. Make a new one the same way and log in again.

## 2. Log in

Open <https://mogdhopaul.com/admin/>, paste the key and press **Log in**.
The device remembers you until you press **Log out**.

## 3. Make changes

**Profile photo**
- At the top of **Photos**, press **Change profile photo** and pick a photo. Drag it inside the frame
  to choose what shows, then save. It replaces the photo beside your name on the home page and the
  picture shown when someone shares a link to your site. **Keep the current photo** cancels.

**Photos**
- **Add photos** lets you pick one or several at once (JPG or PNG; iPhone HEIC photos need to be
  saved as JPG first). They are made smaller on your device and their location data is removed,
  so the original never leaves your phone.
- Type the **Place** (in English) and check the **Date**. They are not written on the photo; search engines and screen readers use them.
- Photos are shown in a fixed frame, so some of each photo is cut off. **Drag the photo** inside its
  frame to choose which part stays; the small frame shows how it looks on the home page.
  **Centre** puts it back in the middle. The whole photo is uploaded, so you can change this any time.
- Every photo appears in the home page's carousel (tapping the middle one opens it on the Photos page)
  and as a tile on the Photos page.

**Projects**
- Edit any field, add or delete projects, and move them up or down.
- **Section** puts a project under *Windows section*, *Chrome extensions* or *Browser web apps*.
- Projects that have their own page on the site (such as AlwaysNumLock or NN-tab) link to it by themselves.
- The home page shows every project as a card. Tick **Show first on home page** for exactly three.
- A card shows the picture in `project-logos/` named after the project's repository, or its initials.
- The short version is used on the home page; leave it empty to use the full description.

**Blog**
- **Write a new article** adds one at the top, dated today. Its **Address** (the end of
  mogdhopaul.com/blog/…/) is made from the title as you type; don't change it after it's published,
  or old links stop working.
- **Topic** sorts it on the blog page. **Tool it's about** adds a card in the middle
  of the article that links to that tool's page, and the tool's page links back to the article. For an
  article about SEO or automation, choose **SEO services (free audit)** or **Projects page** instead.
- **Title in Google** (optional): for a long title, a shorter one (under 56 characters) for Google and
  shared links, so the result isn't cut off. The article keeps its full title.
- **Summary** is shown on the blog page and under the title in Google: keep it under 140 characters.
- **Short answer** (optional) is shown in a box at the top. Answer the question in two or three sentences.
- In the **Article** box: a blank line starts a new paragraph. `## ` at the start of a line makes a
  heading, lines starting with `- ` or `1. ` make a list, `**bold**` is bold, `` `Num Lock` `` shows a
  key, and `[text](https://…)` is a link.
- Each article gets its cover image (the dark blue card with its title and your name) by itself when
  you publish. It is made again if you change the title or topic.
- **Delete** removes the article, its page and its image.

**Text & links**
- Your identity line, home intro, video-editing text, About page sections, WhatsApp, email and
  profile links.
- A blank line starts a new paragraph.
- **Skills**: your tech stack and tools, shown on the home page above your projects as round stamps.
  **Add to tech stack / Add to tools** adds one; type its name and a matching single-colour icon is
  found for it. **Change icon** lets you search for another (try the company name if nothing comes
  up). **Move up / Move down** set the order, **Delete** removes it. An empty group is hidden.
- To add a link, write `[link text](https://example.com)`. Links to your own pages work too:
  `[photos page](/photos/)`.

## 4. Save

Press **Save and publish** at the bottom.
- If something needs fixing (for example a date is missing), the field is highlighted and nothing is saved.
- After saving, the bar shows **Publishing…** and then **Live**.
- If it says **Publishing failed**, the site keeps showing the previous version. Use the link to see
  why, or ask for help.
- If it says **Couldn't check publishing**, your changes are saved; use the link to watch them go live.
- You can keep editing and save again straight away.
- If your key stops working while you save, your changes are kept: paste a new key and they are saved.
- If your text or links were changed somewhere else since you opened the admin, it reloads instead of
  overwriting; make your change again.

Every save is kept in GitHub's history, so any earlier version can be brought back.

## Lost a device?

Go to <https://github.com/settings/personal-access-tokens>, delete the `mogdhopaul admin` key,
and make a new one. The lost device can no longer change anything.

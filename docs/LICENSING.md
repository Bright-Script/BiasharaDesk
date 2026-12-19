# Activation keys

BiasharaDesk only runs with a valid **activation key**: a long string that only the developer can create.
Keys are signed with the developer's private key and checked offline with the public key inside the app,
so they cannot be edited or invented, and the app works without internet.

A key says: what kind it is (**trial**, **subscription** or **full**), when it ends, and which computer it is for.
Full keys never end. Trial and subscription keys end at midnight Kenya time on their end date.

## One-time setup (developer's computer only)

    python scripts/license_tool.py init --name "Your Name" --phone "+2547..." --email "you@example.com"

- Saves the **private key** to `~/.biasharadesk-license/private.pem`. Back it up privately. Never commit it.
  If it is lost, you cannot create keys for builds that contain the matching public key.
- Writes your public key and contact details into `app/core/developer.py`. Commit that file and rebuild.

## At installation

1. Install and start BiasharaDesk. The first screen says "This copy is not activated" and shows the **Computer ID**.
2. Create the key (the key is tied to that computer, so it cannot be copied to another):

       python scripts/license_tool.py issue --shop "Mama Shop" --kind trial --days 14 --machine 1A2B-3C4D-5E6F-7A8B

   Time can be given as `--days`, `--months`, both together, or `--until 2027-03-31`.
3. Paste the printed key into the box and click **Activate**.

## Adding time or making it permanent (no interruption)

The client opens **Settings → Activation** (administrators), pastes the new key and clicks **Activate**. No restart.

- Subscription renewed: `issue --kind subscription --months 3 --machine ... --from-date <current end date>`
  (`--from-date` makes the new time start where the old time ends; leave it out to count from today).
- Fully paid: `issue --kind full --machine ...`

If several keys are entered, the one that gives the longest access is used. A shorter key never reduces access.

## When time runs out

The app shows your name, phone and email, the Computer ID and a box for a new key. Records are never deleted, and the
Recovery tool still works so the client can always export their own data.

## Your records

Every key you create is added to `~/.biasharadesk-license/issued-keys.csv` (shop, kind, end date, computer, key).
Back this file up with the private key.

## Be realistic about "bypass"

Software that runs on the customer's computer can never be made impossible to bypass. These measures stop copying,
editing keys, extending time by hand and simple clock changes. They do not stop an expert who modifies the program itself.
To raise the bar further you would add online activation (a server that approves each computer), code protection
and a contract. Good support and updates are the best protection.

## Notes

- Moving the computer's clock back by more than a day is detected and blocks the app.
- Your own copy needs a key too: `issue --shop "Developer" --kind full --any-computer`. Keep that key private,
  because it works on every computer.
- Updating existing installations to this version locks them until a key is entered.

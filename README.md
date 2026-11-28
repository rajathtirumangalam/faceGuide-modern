# FaceGuide Modern

**Accessible face-positioning guidance and selfie capture for NVDA**

FaceGuide Modern is an NVDA add-on that uses a computer's camera to provide spoken and audio feedback to help a person position their face in the camera view. It also includes a guided selfie-capture flow, a configurable Settings panel, and an audio-led tutorial.

## Current release information

- **Add-on name:** faceGuideModern
- **Version:** 2.0.0
- **Author:** Rajath Tirumangalam
- **Minimum NVDA version:** 2026.1
- **Last tested NVDA version declared in the manifest:** 2026.3
- **Platform:** Windows, 64-bit add-on build
- **Computer vision libraries:** OpenCV and NumPy are bundled with the add-on

The uploaded package includes the computer-vision libraries and the Haar cascade files used for face, eye, and smile detection. A separate system-wide Python or OpenCV installation is not required.

## Features

### Live face-positioning guidance

When FaceGuide is running, it accesses the camera and looks for a face. It can provide feedback about:

- Horizontal position: move your head left or right.
- Vertical position: move your head up or down.
- Approximate camera distance: move a little closer or farther away when the detected face appears too small or too large in the camera frame.
- Face visibility: announces when a face cannot be detected.
- Lighting: warns when the light on the face is too low and announces when lighting improves.
- Head tilt: estimates head tilt from the detected eye positions and provides a spoken correction.
- Centered position: announces when the face is in a suitable position and remains steady briefly.

Distance guidance is based on the apparent size of the detected face in the camera image. It is an estimate, not a physical distance measurement.

### Spoken and beep feedback

The Settings panel lets the user choose:

- Voice only
- Beeps only
- Voice and beeps
- Silent feedback

The add-on uses directional tones for positioning guidance. Spoken guidance repetition can be set to 5, 8, 10, 15, or 20 seconds.

### Selfie capture

Selfie capture is designed as a hands-free, audio-guided process:

1. FaceGuide opens the camera if its live guidance camera is not already running, or uses the existing camera stream if it is running.
2. It looks for a face and checks whether the face remains sufficiently steady across successive frames.
3. It checks for a detectable smile.
4. When the face is steady and a smile is detected, it announces the countdown: three, two, one.
5. It captures and saves the image, then announces the save folder and filename.

If the face and smile cannot be confirmed within 35 seconds, the capture is cancelled and the user is told that no selfie was captured. Low lighting and camera availability can affect the process.

**Default save location:**

`Pictures\FaceGuide Selfies`

**Default filename pattern:**

`FaceGuide_Selfie_YYYY-MM-DD_HH-MM-SS.jpg`

The Settings panel includes selfie-saving options:

- Choose a destination folder with the Browse button, or enter a folder path.
- Set a filename prefix.
- The date and time are appended automatically.

For example, a prefix of `Rajath_Photo` produces a filename such as:

`Rajath_Photo_2026-11-28_22-30-15.jpg`

The prefix is restricted to letters, numbers, hyphens, and underscores. If no custom folder is entered, the default Pictures folder is used. The destination folder is created if it does not already exist.

**Current limitation:** The version in the uploaded add-on does not perform a post-capture blur/sharpness assessment. It confirms that the face was detected, steady, and smiling before capture, but it does not yet announce whether the saved photograph is clear or blurred. Those checks are not the same as a photo sharpness test.

### Settings

Open Settings with **NVDA+Alt+Shift+S**. The current options are:

| Setting | Available choices |
|---|---|
| Language | English, Hindi, Kannada, Malayalam, Tamil, Telugu, Marathi, French, Russian |
| Direction style | Normal directions or clock-face directions |
| Verbosity | Brief, normal, detailed |
| Feedback | Voice only, beeps only, voice and beeps, silent |
| Guidance sensitivity | Low, medium, high |
| Repeat spoken guidance | 5, 8, 10, 15, 20 seconds |
| Mirrored camera interpretation | On or off |
| Selfie save folder | Custom folder or default location |
| Selfie filename prefix | User-defined prefix |

Settings are saved to `faceGuideModern-settings.json` in the NVDA configuration directory. Changes are applied when Save is activated. Cancel closes the panel without saving the edits made in that session.

The language selector offers nine languages. Core guidance phrases have local translations; technical or other phrases without a translation may fall back to English. The language selector should therefore not be interpreted as a promise that every dialog and every announcement is fully translated.

The Settings panel also provides buttons for the Getting Started Tutorial, Shortcut Help, and Community & Feedback.

### Guided audio tutorial

The tutorial is a modeless window, so it can remain open while the user tries the FaceGuide commands. It walks through six lessons:

1. Start and stop FaceGuide.
2. Check FaceGuide status.
3. Open Settings.
4. Capture a selfie.
5. Open the tutorial again.
6. Open Community & Feedback.

Tutorial controls include Repeat, Restart Tutorial, Previous Lesson, Next Lesson, and Close. The tutorial also supports these keyboard shortcuts while its window is active:

| Shortcut | Action |
|---|---|
| Alt+N | Next lesson; on the final lesson, finish the tutorial |
| Alt+P | Previous lesson |
| Alt+R | Restart tutorial from lesson one |

### Community and feedback

The Community & Feedback centre provides actions to:

- Open the FaceGuide Modern GitHub repository, where a signed-in user can activate the Star button.
- Open Gmail or Outlook on the web with a pre-filled feedback message (account sign-in may be required).
- Copy the complete feedback email, including To, CC, subject, and message, for pasting into another email service.
- Copy the feedback email address.
- Copy the GitHub project link for sharing.

FaceGuide cannot sign in to an email account, configure a Windows default email application, or activate a GitHub star on the user's behalf.

## Keyboard shortcuts

The default NVDA gestures are:

| Shortcut | Command |
|---|---|
| NVDA+Alt+G | Start or stop FaceGuide |
| NVDA+Alt+Shift+G | Announce FaceGuide status |
| NVDA+Alt+Shift+S | Open Settings |
| NVDA+Alt+Shift+T | Open the guided audio tutorial |
| NVDA+Alt+Shift+F | Open Community & Feedback |
| NVDA+Alt+Shift+C | Start selfie capture |
| NVDA+Alt+Shift+P | Start selfie capture (alternative gesture) |

Shortcuts can be changed in NVDA under **NVDA menu → Preferences → Input gestures**. Expand **FaceGuide Modern**, select the command, and assign a preferred gesture.

## Installation

1. Download the `.nvda-addon` package.
2. Open the file. NVDA should display the add-on installation prompt.
3. Confirm installation.
4. Restart NVDA if prompted.
5. Use **NVDA+Alt+G** to start FaceGuide.

The add-on package contains its OpenCV and NumPy dependencies. Do not extract individual library files into the system Python installation.

## Camera and privacy notes

- FaceGuide requires a working camera.
- Windows camera privacy settings must allow desktop applications to access the camera.
- Another application using the camera may prevent FaceGuide from opening it.
- Face detection, smile detection, lighting estimates, and head-tilt estimates are computer-vision approximations. They can be affected by camera quality, angle, lighting, facial movement, and other conditions.
- The selfie is saved locally to the configured folder. The add-on's capture code does not upload the image to a remote service.
- Keep the camera lens clean and place a light source in front of you for more reliable detection.

## Troubleshooting

**FaceGuide announces that the camera cannot be opened**

- Check that the camera is connected and enabled.
- Close other applications that may be using the camera.
- Check Windows Settings → Privacy & security → Camera and allow desktop applications to access it.

**No face is detected**

- Face the camera directly.
- Improve the lighting in front of you.
- Move to a position where your face is visible to the camera.

**Selfie capture does not complete**

- Keep your face in the camera view and hold still.
- Use a natural smile that the smile detector can recognise.
- Improve lighting.
- If the 35-second capture window expires, try again.

**Selfie is saved somewhere unexpected**

- Open Settings with NVDA+Alt+Shift+S.
- Review the Selfie Capture – Saving Options section.
- Check the configured folder and filename prefix. An empty folder field means the default `Pictures\FaceGuide Selfies` location is used.

**Need to change a shortcut**

- Open NVDA menu → Preferences → Input gestures → FaceGuide Modern.

## Community and contact

- **GitHub:** https://github.com/rajathtirumangalam/faceGuide-modern
- **Feedback:** rajathtirumangalam@gmail.com
- **Additional contact:** admin@rajathtirumangalam.com

When reporting an issue, include your NVDA version, Windows version, FaceGuide Modern version, the command you used, and any relevant entry from the NVDA log. Please avoid including private information in log excerpts.

## Acknowledgement

FaceGuide Modern is developed by **Rajath Tirumangalam** to make camera-based face positioning and selfie capture more accessible to NVDA users.

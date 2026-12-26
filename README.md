__Requires Blender 5.2 LTS or newer.__ For Blender 4.2 to 4.5, use the [blender-4.2-4.5](https://github.com/Gorgious56/asset_browser_utilities/tree/blender-4.2-4.5) tag.

## Installation

The add-on is a Blender extension. Add its repository once, and Blender tells you when a new release is out.

1. Remove any earlier copy of the add-on: a legacy one in `Edit > Preferences > Add-ons`, one installed from a zip in `Edit > Preferences > Get Extensions`. Saved presets and default values are not carried over.
2. In `Edit > Preferences > System > Network`, enable `Allow Online Access`.
3. In `Edit > Preferences > Get Extensions`, open `Repositories`, press `+`, choose `Add Remote Repository`, tick `Check for Updates on Startup` and paste this URL :

   ```
   https://github.com/Gorgious56/asset_browser_utilities/releases/latest/download/index.json
   ```

4. Search for `Asset Browser Utilities` and click `Install`.

Blender does not update by itself : when a new release is out it shows it in `Get Extensions`, and you click to update. Presets and default values are kept.

Without online access, download the zip of a release, then in `Get Extensions` open the menu at the top right and choose `Install from Disk...`. A copy installed this way gets no update.

## Publishing a release

For maintainers.

1. Raise `version` in `blender_manifest.toml` and merge it into `main`.
2. In the `Actions` tab, run the `Release` workflow on `main`. It runs the tests, builds the zip and `index.json`, and attaches both to a draft release.
3. Edit the notes of the draft, then publish it as the latest release, **not** as a pre-release : Blender reads the latest release only.

To withdraw a release, delete it : Blender then offers the version of the previous release that has an `index.json`.

Features removed because Blender now covers them :

| Removed feature | In Blender |
|---|---|
| Open Blend Folder(s) | Right-click an asset > Open File Location |
| Materials > Replace | Outliner > right-click a material > Data-block > Remap Users |

These no longer appear under "Current File", but still work on external files, folders and user libraries :

| Feature | In Blender, for the current file |
|---|---|
| Assets > Mark | Select items in the Outliner or 3D View > Mark as Asset |
| Assets > Unmark | Select assets > right-click > Clear Asset |
| Catalogs > Move From A to B | Open catalog A, select its assets, drag them onto catalog B |
| Catalogs > Remove From Catalog | Select assets, drag them onto Unassigned |
| Node Trees > Replace | Outliner > right-click a node group > Data-block > Remap Users |
| Author, Description, License, Copyright > Set | Select assets, edit the field in the sidebar and hold Alt while confirming, or right-click the field > Copy to Selected |

This add-on aims to provide several utilities to reduce the time it takes to do operations on large libraries :

Features :

- __Mark Items as Assets__

- __Unmarks Assets__

- __Export Assets__

Export assets from the current file.

You can choose an existing file to append the assets to, or a new filepath will create a brand new file with the assets.

Assets are recognised by a uuid tag. When the export has to create it, the current file is saved, so that it keeps the same tag.

- __Import Assets__

- __Copy From Active To Selected__

![capture (2)](https://user-images.githubusercontent.com/25156105/169009363-1f5b79b3-28fa-491a-906a-106929cdf7bf.gif)

- __Custom Operation(s)__

- __Add Tags__

- __Remove Tags__

- __Add "Smart" tags__

![image](https://user-images.githubusercontent.com/25156105/165244827-2889c441-60ae-4766-b8ab-d7ca6bf5d0d2.png)

![capture](https://user-images.githubusercontent.com/25156105/169003624-6b0ac61a-3232-45ae-8ce9-06bd86594b7d.gif)

- __Generate Image Previews__

- __Setup image previews from disk__

Select a folder on disk containing previews and the addon will automatically match the image files named like assets in the file with their preview.

![BES_49](https://user-images.githubusercontent.com/25156105/149016391-3b026feb-cd40-42a9-a0f3-3894faa99dc9.gif)

- __Extract asset thumbnails to disk__

![capture (1)](https://user-images.githubusercontent.com/25156105/169008746-e8aed658-0e22-4cdc-aeaf-e9895c5bfa2d.gif)

- __Move To or Remove From Catalog__

- __Set Author, Description, Copyright, License__

- __Copy folder structure as catalogs and place assets__

![image](https://user-images.githubusercontent.com/25156105/172049379-96ed55da-667b-44a3-af4f-94cf88bb6f84.png)

Example of asset directory

![image](https://user-images.githubusercontent.com/25156105/172049460-41f5954d-14c0-44ac-b4f6-9ccedb253afc.png)

Result after executing the sort operation

![image](https://user-images.githubusercontent.com/25156105/172049536-6260e781-a318-4a8e-b986-51ac652557ed.png)

- __Merge Materials, Merge or Replace Node Trees__
![image](https://user-images.githubusercontent.com/25156105/184472959-14d06231-c977-48f7-a269-c9b3277884ea.png)

Merge : 
Before

![image](https://user-images.githubusercontent.com/25156105/174472885-0c504c80-f015-4d68-a394-85ec024d2af4.png)

After

![image](https://user-images.githubusercontent.com/25156105/174473077-b5d387b2-bde0-4c56-af38-66605b6b7da5.png)




Specifics :

1. __Filters__

All operators feature a selection set which can be setup in depth to ensure specific asset selections
![image](https://user-images.githubusercontent.com/25156105/165245372-bdd5c72a-663d-4520-b5a5-a72e40546ee8.png)

- Filter by selection (Asset Browser or 3D viewport)
- Filter By item type
- Filter by item name
- Filter by catalog (when applicable)
- Filter by Tag
- Filter by Author

2. __Defaults and presets__

Define default values and presets inside the addon preferences

![image](https://user-images.githubusercontent.com/25156105/165246186-cdb06369-163c-4090-87bb-362e1f26ef87.png)

Setup the preset on top of the operator popup panel

![image](https://user-images.githubusercontent.com/25156105/165246257-10420ffe-6af2-4ea2-86b5-4582d7617a74.png)


4.__Custom Operations__

Add custom operations on top of batch operations, like applying transforms to all assets

![image](https://user-images.githubusercontent.com/25156105/165247805-f7c45856-15d8-47c4-97a2-9d05f9fb572f.png)
![capture](https://user-images.githubusercontent.com/25156105/169005241-aaf64e6c-ce49-4c59-b128-499dcbb2cba9.gif)

Use the custom operation standalone

![image](https://user-images.githubusercontent.com/25156105/165247884-8dc5168c-14bb-4eac-84bb-b12c5d1f99d5.png)


5. __Progress Bar !__

![animation](https://github.com/Gorgious56/asset_browser_utilities/assets/25156105/91f0a226-26dd-482d-af7b-8801271892a4)


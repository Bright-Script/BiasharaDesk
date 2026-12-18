# Releasing a new version

1. Finish and test the changes, then commit and push to `main`. Wait for the green tick under Actions.
2. Pick the next version number (for example 0.3.0) and tag the commit:

       git tag v0.3.0
       git push origin v0.3.0

3. GitHub builds the installers with that version and publishes them on the repository's **Releases** page.
4. To update a shop: close BiasharaDesk on its computer and run the new `BiasharaDesk_Setup.exe`.
   Shop data in `C:\ProgramData\BiasharaDesk` is kept, and the app backs it up before updating its tables.

Note: if the repository is public, anyone can download the releases. Keep it private if you sell the software.

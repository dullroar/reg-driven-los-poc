# Run the demonstration with Docker

This page is for a person who tests the product. You do not type a command on Windows or macOS.

Read these two facts first:

- All data is fictional. Each person, business, loan and credit report is invented.
- The product has no password. Keep it on your own computer. Do not open its port to a network.

Do not enter data about a real person. Nothing in the product is legal advice.

## Install Docker

1. Download Docker Desktop from the [Docker site](https://www.docker.com/products/docker-desktop/).
2. Install Docker Desktop.
3. Start Docker Desktop.
4. Wait until Docker Desktop shows that it runs.

## Get the launcher

A launcher is a small program. Each system has three launchers, one for each column of this table.

| System | Start | End the session <!-- check_terms: ignore the column of the launcher that ends the program --> | Reset |
| --- | --- | --- | --- |
| Windows | `Start LOS Demo.cmd` | `Stop LOS Demo.cmd` | `Reset LOS Demo.cmd` |
| macOS | `Start LOS Demo.command` | `Stop LOS Demo.command` | `Reset LOS Demo.command` |
| Linux | `start-los-demo.sh` | `stop-los-demo.sh` | `reset-los-demo.sh` |

1. Open the [project page](https://github.com/dullroar/reg-driven-los-poc).
2. Select the button **Code**.
3. Select **Download ZIP**.
4. Copy the contents of the ZIP into a folder on your computer (extract the ZIP).
5. Open the folder `launch`.

The launcher gets the image `ghcr.io/dullroar/reg-driven-los-poc`. The image holds the product and the fictional data.

## Start the demonstration

1. Start Docker Desktop.
2. If you use Windows, open `Start LOS Demo.cmd`.
3. If you use macOS, open `Start LOS Demo.command`.
4. If you use Linux, open a terminal in the folder `launch`.
5. If you use Linux, run `bash start-los-demo.sh` in that terminal.
6. Wait until your browser opens the start page.
7. Choose your job role on the start page.

The first start downloads the image. This can take some minutes.

Your system can warn you about a program from the internet. Check that you got the ZIP from the project page.

- On Windows, select **More info**. Then select **Run anyway**.
- On macOS, open **System Settings**, then **Privacy & Security**. Select **Open Anyway**.

You can also open the start page at any time: <http://localhost:8000/start>.

A launcher can open the page of one role. Give the role as the first word after the name of the launcher.
For example, run `bash start-los-demo.sh loan-officer`.

## Stop the demonstration <!-- check_terms: ignore to end the program, not a gate -->

1. If you use Windows, open `Stop LOS Demo.cmd`.
2. If you use macOS, open `Stop LOS Demo.command`.
3. If you use Linux, run `bash stop-los-demo.sh`.

Your work stays on your computer. Start the demonstration again to continue.

## Start again with clean data

A reset deletes all your demonstration work. You cannot get it back.

1. If you use Windows, open `Reset LOS Demo.cmd`.
2. If you use macOS, open `Reset LOS Demo.command`.
3. If you use Linux, run `bash reset-los-demo.sh`.
4. Type `y` when the launcher asks you to confirm.
5. Wait until your browser opens the start page.

A reset also gets the newest image.

## If the page does not open

1. If the launcher says that Docker does not run, start Docker Desktop.
2. If you started Docker Desktop, wait until it shows that it runs.
3. Start the demonstration again.
4. If your browser does not open, type `http://localhost:8000/start` in the address bar.
5. If the page does not show, type `http://127.0.0.1:8000/start` in the address bar.
6. If the launcher says that port 8000 is in use, close the other program that uses it.
7. If the demonstration still does not start, run a reset.

To get help, send the text that the launcher shows to the person who gave you the demonstration.
You can also get the log of the product. Open a terminal and run `docker logs los-demo`.

On Linux, your user must have the right to use Docker. The launcher reports that Docker does not run when it does not.

## Test an image from your own computer

This part is for a developer.

1. Build the image from the folder of the project: `docker build -f Dockerfile.demo -t los-demo:local .`
2. Set the variable `LOS_DEMO_IMAGE` to `los-demo:local`.
3. Run a reset to remove the old container.

A reset deletes the data of the demonstration.

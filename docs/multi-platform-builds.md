# Multi-platform Docker image builds

This guide records how the Morning Edition images were rebuilt for the Ubuntu homelab and how to repeat the process later.

## Why a multi-platform build was needed

The Ubuntu server reports `x86_64`. Docker calls this platform `linux/amd64`. A Mac may use a different CPU architecture, such as ARM64. A normal `docker build` builds for the local Docker engine's default platform, so an image built on one architecture may not run on a host using another. One symptom can be an `exec format error` when the container tries to start an executable.

The published image tags were rebuilt to include both `linux/amd64` and `linux/arm64`. Docker Hub stores a manifest list (also called an image index) for the tag. When a host pulls the tag, Docker selects the image variant matching that host's architecture.

## What the commands do

Run the image build and push commands in a Mac terminal from the repository root. The `morning-builder` helper shown by `docker ps` is running under the Mac's Docker daemon. The Ubuntu host is a separate Docker environment; commands run there over SSH need `sudo` because that account cannot access the Docker API socket directly.

`docker login` authenticates the Docker CLI to Docker Hub so it can push images to the `abinsanty` namespace. The login command prompts for authentication; do not put a password or access token directly in a command or documentation.

The first commands built and pushed images for the local Docker engine's default platform:

```sh
docker build -t abinsanty/morning-edition:latest .
docker push abinsanty/morning-edition:latest

docker build -f cups/Dockerfile -t abinsanty/morning-edition-cups:latest cups
docker push abinsanty/morning-edition-cups:latest
```

The `.` and `cups` arguments are build contexts: directories whose files are available to the Docker build. `-f cups/Dockerfile` selects the CUPS image's Dockerfile. These single-platform pushes were superseded by the multi-platform pushes below.

## Build and push both platforms

Buildx is Docker's extended build command. The `docker-container` driver runs a separate BuildKit builder in a helper container, rather than doing the build inside an application container. `--bootstrap` starts and initializes that builder.

Create and initialize the builder once:

```sh
docker buildx create --name morning-builder --driver docker-container --use
docker buildx inspect --bootstrap
```

If `morning-builder` already exists, do not create it again. Check available builders with `docker buildx ls`; select the existing one with `docker buildx use morning-builder` if needed.

Build and push both platform variants for each image:

```sh
docker buildx build --builder morning-builder --platform linux/amd64,linux/arm64 -f cups/Dockerfile -t abinsanty/morning-edition-cups:latest --push cups
docker buildx build --builder morning-builder --platform linux/amd64,linux/arm64 -t abinsanty/morning-edition:latest --push .
```

`--platform` lists the target operating-system and CPU combinations. `--push` sends the built variants and their manifest list directly to Docker Hub. This is appropriate for a multi-platform build; it does not depend on loading a multi-platform image into the local Docker image store first.

Check the published variants with:

```sh
docker buildx imagetools inspect abinsanty/morning-edition-cups:latest
docker buildx imagetools inspect abinsanty/morning-edition:latest
```

The output should include `linux/amd64` and `linux/arm64`. On the Ubuntu server, `uname -m` returning `x86_64` corresponds to `linux/amd64`.

## Redeploy from Portainer

After pushing an updated tag, tell Portainer to pull the latest image when updating the stack. Otherwise, a host can continue using an older locally cached image. The Compose file uses the same `:latest` tags for each update.

## Stop or remove the Buildx helper

The BuildKit helper is separate from the Morning Edition and CUPS containers. It stays running after builds so the builder can be reused and its cache retained; it does not mean an app build is still running. It is safe to stop after the image pushes have completed.

To stop it but keep the builder configuration for later builds:

```sh
docker buildx stop morning-builder
```

To remove the builder and its helper container entirely:

```sh
docker buildx use default
docker buildx rm morning-builder
```

Removing the builder does not delete images already pushed to Docker Hub. If multi-platform builds are needed again, recreate the builder with the commands above.

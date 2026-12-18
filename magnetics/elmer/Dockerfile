# Elmer FEM from the Elmer developers' own Ubuntu PPA (CSC, ppa:elmer-csc-ubuntu/elmer-csc-ppa) on the official Ubuntu image.
# The PPA builds only for x86-64, so on Apple Silicon this runs under Rosetta: build and run with --platform linux/amd64.
# Gmsh comes from the Ubuntu archive. No third-party images.
FROM --platform=linux/amd64 ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends software-properties-common gpg-agent \
 && add-apt-repository -y ppa:elmer-csc-ubuntu/elmer-csc-ppa \
 && apt-get update \
 && apt-get install -y elmerfem-csc libopenblas0 && apt-get install -y --no-install-recommends gmsh python3 python3-numpy \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /work
CMD ["ElmerSolver"]

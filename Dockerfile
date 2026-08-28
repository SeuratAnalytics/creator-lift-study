# Estimation and pooling environment, pinned for plan section 10.
#
# Section 10 requires the environment be published, not that it be built here.
# This file is the published artifact: a reader builds it and gets the same
# package versions the analysis ran on. Every version is pinned and no tag
# floats, because "latest" would let a reader's rebuild differ from ours in a
# way neither of us could see.
#
# Two pins are load-bearing and are not cosmetic.
#
# BH 1.78.0-0. Boom 0.9 does not compile against current Boost headers: the
# build fails in boost/math/special_functions/math_fwd.hpp on enable_if_t.
# 1.78 is contemporaneous with Boom 0.9 and compiles clean. A floating BH
# breaks this image.
#
# Boom, BoomSpikeSlab and bsts from the CRAN archive. All three were removed
# from CRAN, so CausalImpact -- which plan 5.3 names as the estimator -- cannot
# be installed from the current repository at all. The archive URLs and exact
# versions are the only way to reconstruct it.

FROM r-base:4.3.3

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential gfortran \
      libcurl4-openssl-dev libssl-dev libxml2-dev libgit2-dev \
      libfontconfig1-dev libharfbuzz-dev libfribidi-dev \
      libfreetype6-dev libpng-dev libtiff5-dev libjpeg-dev \
      libglpk-dev libnlopt-dev cmake \
 && rm -rf /var/lib/apt/lists/*

ENV CRAN=https://cloud.r-project.org
ENV ARCHIVE=https://cran.r-project.org/src/contrib/Archive

# Pinned CRAN packages via remotes::install_version, which resolves an exact
# version rather than whatever is current at build time.
RUN R -e "install.packages('remotes', repos=Sys.getenv('CRAN'))" \
 && R -e "remotes::install_version('BH', version='1.78.0-0', repos=Sys.getenv('CRAN'), upgrade='never')"

# CausalImpact chain, archive-only. Order matters: Boom, then BoomSpikeSlab,
# then bsts, then CausalImpact.
RUN R -e "install.packages('${ARCHIVE}/Boom/Boom_0.9.tar.gz', repos=NULL, type='source')" \
 && R -e "install.packages('${ARCHIVE}/BoomSpikeSlab/BoomSpikeSlab_1.2.6.tar.gz', repos=NULL, type='source')" \
 && R -e "install.packages('${ARCHIVE}/bsts/bsts_0.9.9.tar.gz', repos=NULL, type='source')" \
 && R -e "remotes::install_version('CausalImpact', version='1.3.0', repos=Sys.getenv('CRAN'), upgrade='never')"

# Pooling, plan 6.1 and 6.2, and the threshold procedure, plan 7.
RUN R -e "remotes::install_version('metafor',      version='5.0-1', repos=Sys.getenv('CRAN'), upgrade='never')" \
 && R -e "remotes::install_version('clubSandwich', version='0.7.0', repos=Sys.getenv('CRAN'), upgrade='never')" \
 && R -e "remotes::install_version('segmented',    version='2.2-1', repos=Sys.getenv('CRAN'), upgrade='never')" \
 && R -e "remotes::install_version('sandwich',     version='3.1-3', repos=Sys.getenv('CRAN'), upgrade='never')"

# brms and its Stan toolchain. Heaviest layer; kept last so a failure here
# does not invalidate the CausalImpact layers above it.
RUN R -e "remotes::install_version('StanHeaders', version='2.32.10', repos=Sys.getenv('CRAN'), upgrade='never')" \
 && R -e "remotes::install_version('rstan',       version='2.32.6',  repos=Sys.getenv('CRAN'), upgrade='never')" \
 && R -e "remotes::install_version('brms',        version='2.22.0',  repos=Sys.getenv('CRAN'), upgrade='never')"

WORKDIR /study
COPY R/ /study/R/
CMD ["R", "--no-save"]

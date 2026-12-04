#!/usr/bin/env python3
"""
Decides which tag the images get in this CI run, and whether to publish them.

The image tags in docker-compose.yml (for example tkotosz/magento-dev-php:2.4.9-1) are the source of truth:
- the tag in docker-compose.yml is not on Docker Hub yet  -> publish it as it is (first release, or a manual bump)
- it is published, and files under docker/ changed        -> publish the next build number (2.4.9-2),
                                                             and update docker-compose.yml afterwards
- it is published, and nothing under docker/ changed      -> nothing to publish

Usage: plan-image-release.py <docker-compose.yml> <docker/ changed: true|false>
Prints the decision, and writes tag, publish and bump to $GITHUB_OUTPUT when it is set.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request

IMAGE_LINE = re.compile(r"^\s*image:\s*(?P<namespace>[a-z0-9-]+)/(?P<repository>magento-dev-[a-z0-9-]+):(?P<tag>\S+)\s*$")


def read_images(compose_file):
    """Returns (namespace, repositories, tag) of the environment's own images in docker-compose.yml."""
    namespaces, repositories, tags = set(), set(), set()
    with open(compose_file) as f:
        for line in f:
            match = IMAGE_LINE.match(line)
            if match:
                namespaces.add(match["namespace"])
                repositories.add(match["repository"])
                tags.add(match["tag"])
    if len(namespaces) != 1 or len(tags) != 1:
        sys.exit(f"Expected one namespace and one tag for all magento-dev images, found {sorted(namespaces)} {sorted(tags)}")
    return namespaces.pop(), sorted(repositories), tags.pop()


def published_build_numbers(namespace, repository, magento_version):
    """Build numbers N of the <magento_version>-N tags of one Docker Hub repository (empty if it doesn't exist)."""
    pattern = re.compile(rf"^{re.escape(magento_version)}-(\d+)$")
    url = (f"https://hub.docker.com/v2/namespaces/{namespace}/repositories/{repository}/tags"
           f"?page_size=100&name={magento_version}-")
    numbers = set()
    while url:
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                page = json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return numbers
            raise
        for result in page.get("results", []):
            match = pattern.match(result["name"])
            if match:
                numbers.add(int(match[1]))
        url = page.get("next")
    return numbers


def plan(current_tag, published_numbers, docker_changed):
    """Returns (tag, publish, bump)."""
    magento_version, _, current_number = current_tag.rpartition("-")
    if not magento_version or not current_number.isdigit():
        sys.exit(f"Image tag {current_tag!r} is not <magento version>-<build number>")
    if int(current_number) not in published_numbers:
        return current_tag, True, False
    if not docker_changed:
        return current_tag, False, False
    return f"{magento_version}-{max(published_numbers) + 1}", True, True


def main():
    compose_file, docker_changed = sys.argv[1], sys.argv[2] == "true"
    namespace, repositories, current_tag = read_images(compose_file)
    magento_version = current_tag.rpartition("-")[0]

    published = set()
    for repository in repositories:
        numbers = published_build_numbers(namespace, repository, magento_version)
        print(f"{namespace}/{repository}: published {magento_version} builds {sorted(numbers) or 'none'}")
        published |= numbers

    tag, publish, bump = plan(current_tag, published, docker_changed)
    print(f"docker-compose.yml tag: {current_tag}, docker/ changed: {docker_changed}")
    print(f"-> tag: {tag}, publish: {publish}, update docker-compose.yml: {bump}")

    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.write(f"tag={tag}\npublish={str(publish).lower()}\nbump={str(bump).lower()}\n"
                         f"current_tag={current_tag}\nnamespace={namespace}\n"
                         f"repositories={json.dumps(repositories)}\n")


if __name__ == "__main__":
    main()

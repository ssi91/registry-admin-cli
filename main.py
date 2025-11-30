import base64
import dataclasses
import os

import requests
from dotenv import load_dotenv


class BasicAuth:
    def __init__(self, username, password):
        self.username = username
        self.password = password

    def http_headers(self):
        credentials = f"{self.username}:{self.password}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        return {
            "Authorization": f"Basic {encoded_credentials}"
        }


@dataclasses.dataclass
class Actions:
    DELETE = "delete"


class Registry:
    actions: Actions = Actions()

    def __init__(self, creds, base_url):
        self.creds = creds
        self.base_url = base_url

    def images(self, _filter=None):
        def filter_images(images):
            return images

        allowed_images = []
        url = self.base_url + "/v2/_catalog"
        headers = self.creds.http_headers()
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        try:
            allowed_images = data["repositories"]
        except KeyError:
            # TODO: Handle missing 'repositories' key gracefully
            pass
        return filter_images(allowed_images)

    def tags(self, image):
        def filter_tags(tags):
            return tags

        allowed_tags = []
        url = f"{self.base_url}/v2/{image}/tags/list"
        headers = self.creds.http_headers()
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        try:
            allowed_tags = data["tags"]
        except KeyError:
            # TODO: Handle missing 'tags' key gracefully
            pass
        return filter_tags(allowed_tags)

    def action(self, action, image, tag):
        actions_map = {
            self.actions.DELETE: self._delete_image_tag,
        }
        try:
            action_handler = actions_map[action]
        except KeyError:
            # TODO: Handle unknown action gracefully
            pass
        return action_handler(image, tag)

    def _delete_image_tag(self, image, tag):
        digest_url = self.base_url + f"/v2/{image}/manifests/{tag}"
        headers = self.creds.http_headers()
        headers["Accept"] = "application/vnd.docker.distribution.manifest.v2+json"
        response = requests.head(digest_url, headers=headers)
        response.raise_for_status()
        digest = response.headers["Docker-Content-Digest"]

        delete_url = self.base_url + f"/v2/{image}/manifests/{digest}"
        response = requests.delete(delete_url, headers=headers)
        response.raise_for_status()


special_commands = {
    # Apply action to all images/tags
    "all": None,
    "a": None,
    # Go back to previous menu
    "back": None,
    "b": None,
    # Quit the tool
    "quit": None,
    "q": None,
}


def main():
    username = os.getenv("REGISTRY_USER")
    password = os.getenv("REGISTRY_PASSWORD")
    registry_url = os.getenv("REGISTRY_URL")
    creds = BasicAuth(username, password)
    registry = Registry(creds, registry_url)

    print("Registry Admin Tool")
    while True:
        print("===================")
        print("Available images:")
        images = registry.images()
        for idx, image in enumerate(images):
            print(f"{idx + 1}. {image}")
        image_choice = int(input("Select an image by number: ")) - 1
        selected_image = images[image_choice]
        print("Selected image:", selected_image)

        tags = registry.tags(selected_image)
        print(f"{selected_image}: Available tags:")
        for idx, tag in enumerate(tags):
            print(f"{idx + 1}. {tag}")
        tag_choice = input(f"{selected_image}: Select a tag by number: ")
        if tag_choice in ("all", "a"):
            selected_tags = tags
        else:
            tag_choice = int(tag_choice) - 1
            selected_tags = [tags[tag_choice]]
        actions = [Actions.DELETE]
        print(f"{selected_image}: Available actions:")
        for idx, action in enumerate(actions):
            print(f"{idx + 1}. {action}")
        action_choice = int(input(f"{selected_image}: Select an action by number: ")) - 1
        selected_action = actions[action_choice]
        for selected_tag in selected_tags:
            print(f"Performing action '{selected_action}' on {selected_image}:{selected_tag}")
            registry.action(selected_action, selected_image, selected_tag)


if __name__ == "__main__":
    load_dotenv()
    main()

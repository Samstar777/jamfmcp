from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class JamfBaseModel(BaseModel):
    """Base for all model configs"""

    model_config = ConfigDict(
        populate_by_name=True,  # allows alias OR field name
        str_strip_whitespace=True,
    )


class DeploymentType(StrEnum):
    SELF_SERVICE = "SELF_SERVICE"
    INSTALL_AUTOMATICALLY = "INSTALL_AUTOMATICALLY"


class UpdateBehavior(StrEnum):
    AUTOMATIC = "AUTOMATIC"
    MANUAL = "MANUAL"


class MediaSourceType(StrEnum):
    JAMF_SERVER = "JAMF_SERVER"
    EXTERNAL_URL = "EXTERNAL_URL"


class HashType(StrEnum):
    MD5 = "MD5"
    SHA_256 = "SHA_256"
    SHA_512 = "SHA_512"


class InstallationSummary(JamfBaseModel):
    """Installation status counts for a deployment."""

    installed: int = 0
    available: int = 0
    in_progress: int = Field(default=0, alias="inProgress")
    failed: int = 0
    unqualified: int = 0


class MediaSource(JamfBaseModel):
    """Original media source for an app installer."""

    hash_type: HashType = Field(alias="hashType")
    hash: str
    url: str


class JamfReference(JamfBaseModel):
    """Generic ID/name reference pattern for reuse throughout API."""

    id: str
    name: str | None = None


class AppInstallerTitleSummary(JamfBaseModel):
    """Summary info from v1/app-installers/titles endpoint."""

    id: str  # appTitleId
    bundle_id: str = Field(alias="bundleId")
    title_name: str = Field(alias="titleName")
    publisher: str
    icon_url: str = Field(alias="iconUrl")
    version: str
    installation_path_shared: bool = Field(alias="installationPathShared")


class AppInstallerTitle(AppInstallerTitleSummary):
    """Full detail from v1/app-installers/titles/{id} endpoint."""

    size_in_bytes: int = Field(alias="sizeInBytes")
    minimum_os_version: str = Field(alias="minimumOsVersion")
    language: str = ""
    availability_date: datetime = Field(alias="availabilityDate")
    package_signing_identity: str = Field(alias="packageSigningIdentity")
    installer_package_hash_type: HashType = Field(alias="installerPackageHashType")
    installer_package_hash: str = Field(alias="installerPackageHash")
    short_version: str = Field(alias="shortVersion")
    architecture: str
    original_media_sources: list[MediaSource] = Field(
        default_factory=list, alias="originalMediaSources"
    )
    original_terms_and_conditions: list[str] = Field(
        default_factory=list, alias="originalTermsAndConditions"
    )
    media_source_type: MediaSourceType = Field(alias="mediaSourceType")
    launch_daemon_included: bool = Field(alias="launchDaemonIncluded")
    notification_available: bool = Field(alias="notificationAvailable")
    suppress_auto_update: bool = Field(alias="suppressAutoUpdate")


class DeploymentAppInfo(JamfBaseModel):
    """Nested app info within deployment list response."""

    id: str
    latest_version: str = Field(alias="latestVersion")
    selected_version: str = Field(alias="selectedVersion")
    bundle_id: str = Field(alias="bundleId")
    version_removed: bool = Field(alias="versionRemoved")
    deployed_version: str = Field(alias="deployedVersion")
    title_available_in_ais: bool = Field(alias="titleAvailableInAis")
    icon_url: str = Field(alias="iconUrl")
    media_source_type: MediaSourceType = Field(alias="mediaSourceType")


class SelfServiceCategory(JamfBaseModel):
    """Category assignment for Self Service."""

    id: str
    featured: bool = False


class SelfServiceSettings(JamfBaseModel):
    """Self Service display settings for a deployment."""

    include_in_featured_category: bool = Field(default=False, alias="includeInFeaturedCategory")
    include_in_compliance_category: bool = Field(default=False, alias="includeInComplianceCategory")
    force_view_description: bool = Field(default=False, alias="forceViewDescription")
    description: str | None = None
    categories: list[SelfServiceCategory] = Field(default_factory=list)


class NotificationSettings(JamfBaseModel):
    """Notification/deadline settings for a deployment."""

    notification_message: str | None = Field(default=None, alias="notificationMessage")
    notification_interval: int | None = Field(default=None, alias="notificationInterval")
    deadline_message: str | None = Field(default=None, alias="deadlineMessage")
    deadline: str | None = None
    quit_delay: int | None = Field(default=None, alias="quitDelay")
    complete_message: str | None = Field(default=None, alias="completeMessage")
    relaunch: bool | None = None
    suppress: bool | None = None


class AppInstallerDeploymentSummary(JamfBaseModel):
    """Summary from v1/app-installers/deployments list endpoint."""

    id: str
    name: str
    enabled: bool
    deployment_type: DeploymentType = Field(alias="deploymentType")
    update_behavior: UpdateBehavior = Field(alias="updateBehavior")
    site: JamfReference
    smart_group: JamfReference = Field(alias="smartGroup")
    category: JamfReference
    computer_statuses: InstallationSummary = Field(alias="computerStatuses")
    app: DeploymentAppInfo


class AppInstallerDeployment(JamfBaseModel):
    """Full detail from v1/app-installers/deployments/{id}."""

    id: str
    name: str
    enabled: bool
    app_title_id: str = Field(alias="appTitleId")
    deployment_type: DeploymentType = Field(alias="deploymentType")
    update_behavior: UpdateBehavior = Field(alias="updateBehavior")
    category_id: str = Field(alias="categoryId")
    site_id: str = Field(alias="siteId")
    smart_group_id: str = Field(alias="smartGroupId")
    install_predefined_config_profiles: bool = Field(alias="installPredefinedConfigProfiles")
    title_available_in_ais: bool = Field(alias="titleAvailableInAis")
    trigger_admin_notifications: bool = Field(alias="triggerAdminNotifications")
    notification_settings: NotificationSettings = Field(alias="notificationSettings")
    self_service_settings: SelfServiceSettings = Field(alias="selfServiceSettings")
    selected_version: str = Field(alias="selectedVersion")
    latest_available_version: str = Field(alias="latestAvailableVersion")
    version_removed: bool = Field(alias="versionRemoved")


# Ignored system apps
IGNORED_APPS = [
    "Passwords.app",
    "Journal.app",
    "Calculator.app",
    "Script Editor.app",
    "Siri.app",
    "Image Capture.app",
    "VoiceOverUtilityCacheBuilder.app",
    "Maps.app",
    "WeatherMenu.app",
    "Time Machine.app",
    "Phone.app",
    "Weather.app",
    "Contacts.app",
    "PasswordsMenuBarExtra.app",
    "Stocks.app",
    "Calendar.app",
    "Notes.app",
    "Photo Booth.app",
    "Stickies.app",
    "Screen Sharing.app",
    "FindMy.app",
    "Font Book.app",
    "Digital Color Meter.app",
    "Screenshot.app",
    "News.app",
    "Music.app",
    "Books.app",
    "TextEdit.app",
    "Preview.app",
    "Image Playground.app",
    "Tips.app",
    "Activity Monitor.app",
    "ColorSync Utility.app",
    "System Information.app",
    "Boot Camp Assistant.app",
    "System Settings.app",
    "Dictionary.app",
    "QuickTime Player.app",
    "Shortcuts.app",
    "Bluetooth File Exchange.app",
    "Magnifier.app",
    "App Store.app",
    "Audio MIDI Setup.app",
    "Games.app",
    "Freeform.app",
    "Migration Assistant.app",
    "Disk Utility.app",
    "Console.app",
    "VoiceOver Utility.app",
    "VoiceMemos.app",
    "FaceTime.app",
    "Print Center.app",
    "Home.app",
    "AirPort Utility.app",
    "Clock.app",
    "Podcasts.app",
    "Messages.app",
    "Apps.app",
    "Photos.app",
    "Automator.app",
    "Mail.app",
    "Terminal.app",
    "Grapher.app",
    "Reminders.app",
    "TV.app",
    "iPhone Mirroring.app",
    "Mission Control.app",
    "Chess.app",
]

# App Automatic Update Design

## Background

The system needs a lightweight update center for a mobile app with both Android and iOS clients. The app will call a backend endpoint to get the latest published version information. When the installed version is behind the latest published version, the app will decide how to prompt the user and how to start the update flow.

This feature only covers update checking and update metadata delivery. It does not cover backend-enforced version blocking, a management UI, or package upload workflows.

## Confirmed Scope

### In Scope

- Add a dedicated app version release table
- Provide a public update-check endpoint
- Support both Android and iOS
- Return enough metadata for the client to decide whether to update
- Allow release records to be maintained directly in the database

### Out of Scope

- Backend management page
- Force update enforcement by the backend
- Minimum-version request interception
- Gray release or channel-based release
- Package upload, package signing, or package storage management
- Backend proxy download of large app packages

## Design Decision

Use a dedicated release table instead of `sys_config`.

Reasons:

- Android and iOS release metadata are structured and will grow over time
- Release history needs to remain queryable and auditable
- Platform-specific fields such as Android `download_url` and iOS `install_url` should not be flattened into scattered config keys
- Future extension to gray release, channels, or minimum supported versions stays straightforward

The backend will act only as an update metadata service. App packages and iOS installation assets remain hosted at externally accessible URLs.

## Asset Location Convention

The current local Android package path provided by the user is:

- `app/android/__UNI__502F1B1__20260426095437.apk`

The repository also already contains:

- `app/android/`
- `app/ios/`

The current uni-app client runtime app identifier is:

- `__UNI__502F1B1`

If the mobile client uses runtime `appId` as `appCode` when calling the update endpoint, release rows in `app_version_release` should use the same value for `app_code`.

These directories can be treated as the local release asset staging area for this project.

Important distinction:

- A local filesystem path is only the server-side storage location
- The mobile client still needs a reachable URL in `download_url` or `install_url`

So even if release files are stored under `app/android` or `app/ios`, the published database record should still store the final client-facing URL.

## Data Model

### Table Name

`app_version_release`

### Columns

| Column | Type | Description |
| --- | --- | --- |
| `id` | bigint / int | Primary key |
| `app_code` | varchar(64) | Application identifier, supports future multi-app use |
| `platform` | varchar(16) | `android` or `ios` |
| `version_name` | varchar(64) | Human-readable version such as `1.2.3` |
| `version_code` | int | Numeric version used for comparison |
| `release_notes` | text / varchar(2000) | Update notes shown to users |
| `download_url` | varchar(500) | APK download URL for Android, optional fallback URL for iOS |
| `install_url` | varchar(500) | iOS internal distribution installation URL such as `itms-services://...` |
| `is_published` | char(1) | Whether this record is active for release lookup, `Y` or `N` |
| `published_at` | datetime | Release publication time |
| `create_time` | datetime | Record creation time |
| `update_time` | datetime | Record update time |
| `remark` | varchar(500) | Optional note |

### Recommended Constraints

- Add an index on `(app_code, platform, is_published, version_code)`
- `platform` only allows `android` and `ios`
- `is_published` only allows `Y` and `N`
- `version_code` must be a positive integer
- Android published records should provide `download_url`
- iOS published records should provide `install_url`

### Version Comparison Rule

The backend compares `currentVersionCode` from the client against the latest published `version_code`.

- If `latest.version_code > currentVersionCode`, then `hasUpdate = true`
- Otherwise `hasUpdate = false`

`version_name` is display-only and must not be used for version ordering.

## API Design

### Endpoint

`GET /app/version/check`

This endpoint should be public and should not require login authentication. The client needs to be able to check updates before or without a business login flow.

### Request Parameters

| Parameter | Required | Type | Description |
| --- | --- | --- | --- |
| `appCode` | yes | string | App identifier |
| `platform` | yes | string | `android` or `ios` |
| `currentVersionCode` | yes | int | Installed app version code |
| `currentVersionName` | no | string | Installed version name, used only for diagnostics or logging |

### Response Structure

The endpoint should follow the existing backend response convention and return the payload inside `data`.

Example when an update exists:

```json
{
  "code": 200,
  "msg": "操作成功",
  "success": true,
  "time": "2026-04-29T10:00:00",
  "data": {
    "hasUpdate": true,
    "appCode": "mes-app",
    "platform": "android",
    "latestVersionName": "1.2.3",
    "latestVersionCode": 10203,
    "releaseNotes": "修复若干问题",
    "publishedAt": "2026-04-29T09:30:00",
    "downloadUrl": "https://example.com/app/mes-app-1.2.3.apk",
    "installUrl": null
  }
}
```

Example when no update exists:

```json
{
  "code": 200,
  "msg": "操作成功",
  "success": true,
  "time": "2026-04-29T10:00:00",
  "data": {
    "hasUpdate": false,
    "appCode": "mes-app",
    "platform": "ios",
    "latestVersionName": "1.2.3",
    "latestVersionCode": 10203,
    "releaseNotes": "修复若干问题",
    "publishedAt": "2026-04-29T09:30:00",
    "downloadUrl": "https://example.com/app/mes-app-1.2.3.ipa",
    "installUrl": "itms-services://?action=download-manifest&url=https://example.com/app/mes-app-1.2.3.plist"
  }
}
```

### Lookup Rule

For the requested `appCode` and `platform`, select the latest active record using:

- `is_published = 'Y'`
- order by `version_code desc`
- use `published_at desc` as a secondary sort when needed

If no published record exists, still return a successful response with `hasUpdate = false` and the following explicit empty payload values:

- `latestVersionName = null`
- `latestVersionCode = null`
- `releaseNotes = null`
- `publishedAt = null`
- `downloadUrl = null`
- `installUrl = null`

The endpoint should not treat "no release yet" as a server error.

## Platform Behavior

### Android

- The client uses `downloadUrl` to download the APK
- The backend only returns metadata and does not stream the APK
- Installation confirmation remains client-side and device-side

### iOS Internal Distribution

- The client uses `installUrl` as the primary installation entry
- `installUrl` should point to an `itms-services` manifest URL backed by an externally accessible `plist`
- `downloadUrl` may still be stored for operations or troubleshooting, but the client should prefer `installUrl`

## Publishing Workflow

The release workflow is database-driven.

1. Upload or place the APK, IPA, and iOS manifest assets at externally reachable URLs
2. Insert a new row into `app_version_release`
3. Set `is_published` to active
4. Ensure the new `version_code` is higher than the previous published record for the same app and platform

For the current project layout, the physical release assets may be maintained under:

- Android: `app/android/`
- iOS: `app/ios/`

But the release row must store the final public URL rather than the local Windows path.

Rollback is handled by marking a bad record as unpublished. Once the bad record is inactive, the lookup naturally falls back to the next newest published version.

## Backend Integration Approach

The implementation should follow existing backend layering:

- `module_admin/entity/do/` for the SQLAlchemy entity
- `module_admin/entity/vo/` for request and response models
- `module_admin/dao/` for query access
- `module_admin/service/` for update-check business logic
- `module_admin/controller/` for the public endpoint
- `tests/` for update-check service coverage

The controller should use the existing response style from `ResponseUtil.success(...)`.

## Error Handling

Expected handling:

- Invalid `platform`: return a business validation error
- Negative or zero `currentVersionCode`: return a business validation error
- No published release found: return success with `hasUpdate = false`
- Missing required URL on a published release: treat as invalid release data and return a business error or exclude the record based on implementation choice

The recommended implementation is to validate release completeness in service logic so that broken release records fail fast instead of producing misleading update payloads.

## Testing Requirements

Implementation should include service-level tests for:

- Android update available
- Android already latest
- iOS update available
- No published release exists
- Multiple published records choose the highest `version_code`
- Invalid platform input

## Future Extension Points

The data model is intentionally compatible with future additions such as:

- `force_update`
- `min_supported_version_code`
- `channel`
- `gray_group`
- rollout percentage

These are intentionally not part of the first implementation.

## Final Decision Summary

- Use a dedicated `app_version_release` table
- Provide a public `GET /app/version/check` endpoint
- Compare versions by integer `version_code`
- Return update metadata only
- Let the app handle prompt, download, and install flow
- Do not build a management UI in this phase
- Do not enforce minimum version or force update in this phase

## Implementation Notes

- The implemented check endpoint is `GET /app/version/check`
- The endpoint is public and does not require login
- The backend only returns update metadata and does not proxy package downloads
- Android clients should use `downloadUrl`
- iOS internal-distribution clients should use `installUrl`

// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <cerrno>
#include <cstdlib>
#include <dirent.h>
#include <fcntl.h>
#include <string_view>
#include <string>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

namespace ffmpegdirect
{
class IonTimeshiftSession
{
public:
  IonTimeshiftSession() = default;
  IonTimeshiftSession(const IonTimeshiftSession&) = delete;
  IonTimeshiftSession& operator=(const IonTimeshiftSession&) = delete;
  ~IonTimeshiftSession() { Release(); }

  bool ReserveLocal(const std::string& base, const std::string& id)
  {
    if (m_owner >= 0 || !ValidId(id) || base.size() < 2 || base[0] != '/')
      return false;

    const std::string record = "ION Legacy FFmpeg Direct timeshift v2\n" + id + "\n";
    m_id = id;
    m_parent = open(base.c_str(), O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (m_parent < 0)
      return false;
    // Creation (including a collision with a symlink) is decided by the filesystem.
    if (mkdirat(m_parent, m_id.c_str(), 0700) == 0)
    {
      m_directory = openat(m_parent, m_id.c_str(), O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
      if (m_directory >= 0)
      {
        m_owner = openat(m_directory, OWNER, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
                         0600);
        if (m_owner >= 0 && flock(m_owner, LOCK_EX | LOCK_NB) == 0 &&
            write(m_owner, record.data(), record.size()) == static_cast<ssize_t>(record.size()))
        {
          // Anchor VFS operations to the opened directory even if its parent is renamed.
          m_path = "/proc/self/fd/" + std::to_string(m_directory);
          return true;
        }
      }
    }
    Release();
    return false;
  }

  bool ReserveRemote(const std::string& base,
                     const std::string& id,
                     const std::string& temp,
                     bool (*createExclusive)(const char*))
  {
    if (m_owner >= 0 || !ValidId(id) || !createExclusive || temp.empty() || temp[0] != '/')
      return false;

    std::string lock = temp + "/ion-timeshift-XXXXXX";
    const std::string path = base + "/" + id;
    m_owner = mkostemp(lock.data(), O_CLOEXEC);
    if (m_owner < 0)
      return false;
    // The local descriptor stays locked, and the server reserves the pathname atomically.
    // Even after a crash, a leftover directory cannot be mistaken for a new reservation.
    if (unlink(lock.c_str()) == 0 && flock(m_owner, LOCK_EX | LOCK_NB) == 0 &&
        createExclusive(path.c_str()))
    {
      m_path = path;
      return true;
    }
    Release();
    return false;
  }

  const std::string& Path() const { return m_path; }

  void Release()
  {
    if (m_directory >= 0)
    {
      struct stat opened{}, current{};
      if (OnlyOwnerRemains() && fstat(m_directory, &opened) == 0 &&
          fstatat(m_parent, m_id.c_str(), &current, AT_SYMLINK_NOFOLLOW) == 0 &&
          opened.st_dev == current.st_dev && opened.st_ino == current.st_ino)
      {
        if (m_owner >= 0)
          unlinkat(m_directory, OWNER, 0);
        unlinkat(m_parent, m_id.c_str(), AT_REMOVEDIR);
      }
      close(m_directory);
      m_directory = -1;
    }
    if (m_owner >= 0)
    {
      close(m_owner);
      m_owner = -1;
    }
    if (m_parent >= 0)
    {
      close(m_parent);
      m_parent = -1;
    }
    m_path.clear();
  }

private:
  static constexpr char PREFIX[] = "ffmpegdirect-ion-v2-";
  static constexpr char OWNER[] = ".ion-owner";

  static bool ValidId(const std::string& id)
  {
    return id.compare(0, sizeof(PREFIX) - 1, PREFIX) == 0 &&
           id.size() == sizeof(PREFIX) - 1 + 32 &&
           id.find_first_not_of("0123456789abcdef", sizeof(PREFIX) - 1) == std::string::npos;
  }

  bool OnlyOwnerRemains() const
  {
    const int fd = openat(m_directory, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (fd < 0)
      return false;
    DIR* directory = fdopendir(fd);
    if (!directory)
    {
      close(fd);
      return false;
    }
    bool empty;
    while (true)
    {
      errno = 0;
      const auto* entry = readdir(directory);
      if (!entry)
      {
        empty = errno == 0;
        break;
      }
      const std::string_view name(entry->d_name);
      if (name != "." && name != ".." && name != OWNER)
      {
        empty = false;
        break;
      }
    }
    closedir(directory);
    return empty;
  }

  int m_parent{-1};
  int m_directory{-1};
  int m_owner{-1};
  std::string m_id;
  std::string m_path;
};
} // namespace ffmpegdirect

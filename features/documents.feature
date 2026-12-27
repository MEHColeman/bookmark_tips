Feature: The documents of this project hold together
  A link in a living document leads to a file that is there. Records of past
  work are left out, because they describe the project as it was.

  Scenario: every link in the living documents leads somewhere
    Given the living documents of the project
    When each relative link in them is followed
    Then every one leads to a file or a folder
